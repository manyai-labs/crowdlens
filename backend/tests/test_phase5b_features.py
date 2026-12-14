"""Tests for PR #76 features:
1. 1-Click Parallel Multi-Model Run (POST /api/report/compare-models/run-parallel)
2. Executive Slide Deck Exports (single report & consensus diff ?format=slides)
3. Custom Saved Scenario Templates (/api/graph/templates*)
"""

from __future__ import annotations

import pytest

from app import create_app
from app.config import Config
from app.models.task import TaskManager
from app.services.report_agent import Report, ReportManager, ReportOutline, ReportSection, ReportStatus


@pytest.fixture
def client(tmp_path, monkeypatch):
    uploads_dir = str(tmp_path / "uploads")
    control_db = str(tmp_path / "crowdlens.db")
    graph_db = str(tmp_path / "graph.db")
    monkeypatch.setenv("AUTH_ENABLED", "false")
    monkeypatch.setenv("STARTUP_STATUS_CHECK", "false")
    monkeypatch.setenv("GRAPH_BACKEND", "sqlite")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "none")
    monkeypatch.setenv("UPLOAD_FOLDER", uploads_dir)
    monkeypatch.setenv("CONTROL_DB_PATH", control_db)
    monkeypatch.setenv("GRAPH_DB_PATH", graph_db)
    monkeypatch.setattr(Config, "GRAPH_BACKEND", "sqlite")
    monkeypatch.setattr(Config, "EMBEDDING_PROVIDER", "none")
    monkeypatch.setattr(Config, "UPLOAD_FOLDER", uploads_dir)
    monkeypatch.setattr(Config, "CONTROL_DB_PATH", control_db)
    monkeypatch.setattr(Config, "GRAPH_DB_PATH", graph_db)
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _sample_report(report_id: str, *, provider: str, model: str, title: str) -> Report:
    return Report(
        report_id=report_id,
        simulation_id="sim_pair_123",
        graph_id="graph_pair_123",
        simulation_requirement="Evaluate enterprise response to pricing tier migration.",
        status=ReportStatus.COMPLETED,
        outline=ReportOutline(
            title=title,
            summary="Stakeholders split between enterprise SLA adoption and mid-market churn risk.",
            sections=[
                ReportSection(
                    title="Stakeholder Positions",
                    content="- Enterprise Buyers support the compliance tier [doc_1].\n- Mid-Market Teams oppose the 28% increase [doc_2].",
                    evidence_cards=[{"source_id": "doc_1"}],
                ),
            ],
        ),
        markdown_content=f"# {title}\n\nEnterprise Buyers support the SLA tier [doc_1].",
        llm_provider=provider,
        llm_model=model,
        quality_score={"score": 97.0},
        timing={"total_seconds": 14.5},
        forecast={
            "status": "completed",
            "probabilities": [
                {"outcome": "Partial concession", "probability": 0.62},
                {"outcome": "Full rollout", "probability": 0.38},
            ],
        },
        source_grounding={"original_sources": [{"document_id": "doc_1"}]},
    )


# ---------- Feature 1: Parallel 2-Model Runner ----------


def test_run_parallel_model_comparison_validation_and_launch(client, monkeypatch):
    baseline = _sample_report("report_base_1", provider="venice", model="deepseek-v4-1-flash", title="Baseline")
    monkeypatch.setattr(
        ReportManager,
        "get_report",
        classmethod(lambda cls, rid: baseline if rid == baseline.report_id else None),
    )
    monkeypatch.setattr(
        "app.api.report.resolve_provider_credentials",
        lambda prov: {
            "provider": prov,
            "label": "Venice AI" if prov == "venice" else "MiniMax",
            "api_key": f"secret-{prov}",
            "base_url": f"https://api.{prov}.example/v1",
            "default_model": "deepseek-v4-1-flash" if prov == "venice" else "MiniMax-M3",
        }
        if prov in {"venice", "minimax"}
        else (_ for _ in ()).throw(ValueError(f"provider_not_configured:{prov}")),
    )

    # Validation checks
    r_no_confirm = client.post("/api/report/compare-models/run-parallel", json={"source_report_id": baseline.report_id})
    assert r_no_confirm.status_code == 400

    r_same_model = client.post(
        "/api/report/compare-models/run-parallel",
        json={
            "source_report_id": baseline.report_id,
            "confirmed": True,
            "targets": [
                {"provider": "venice", "model": "deepseek-v4-1-flash"},
                {"provider": "venice", "model": "deepseek-v4-1-flash"},
            ],
        },
    )
    assert r_same_model.status_code == 400
    assert "different" in r_same_model.get_json()["error"].lower()

    # Successful parallel launch (stub out background threads so no real LLM call executes)
    started = []
    monkeypatch.setattr(
        TaskManager,
        "start_task",
        lambda self, task_id, target, args=(), *, name=None: started.append((task_id, name)),
    )

    r_ok = client.post(
        "/api/report/compare-models/run-parallel",
        json={
            "source_report_id": baseline.report_id,
            "confirmed": True,
            "max_requests": 24,
            "max_seconds": 300,
            "targets": [
                {"provider": "venice", "model": "deepseek-v4-1-flash"},
                {"provider": "minimax", "model": "MiniMax-M3"},
            ],
        },
    )
    assert r_ok.status_code == 202
    data = r_ok.get_json()["data"]
    assert data["batch_id"].startswith("batch_")
    assert data["per_run_max_requests"] == 12
    assert len(data["runs"]) == 2
    assert {r["side"] for r in data["runs"]} == {"left", "right"}
    assert {r["provider"] for r in data["runs"]} == {"venice", "minimax"}
    assert data["runs"][0]["report_id"] != data["runs"][1]["report_id"]
    assert len(started) == 2


# ---------- Feature 2A: Executive Slide Deck Exports ----------


def test_executive_slide_deck_exports_single_and_consensus(client, monkeypatch):
    left = _sample_report(
        "report_slide_a",
        provider="venice",
        model="deepseek-v4-1-flash",
        title="Pricing <script>xss()</script> Strategy",
    )
    right = _sample_report(
        "report_slide_b",
        provider="minimax",
        model="MiniMax-M3",
        title="Pricing Strategy — Second Run",
    )
    monkeypatch.setattr(
        ReportManager,
        "get_report",
        classmethod(lambda cls, rid: left if rid == left.report_id else (right if rid == right.report_id else None)),
    )
    monkeypatch.setattr(
        "app.services.model_diff_service._load_simulation_stakeholder_names",
        lambda sim_id: ["Enterprise Buyers", "Mid-Market Teams"],
    )

    # Single-report slides export
    single_resp = client.get(f"/api/report/{left.report_id}/export/slides")
    assert single_resp.status_code == 200
    assert f"{left.report_id}-executive-slides.html" in single_resp.headers.get("Content-Disposition", "")
    assert b"@media print" in single_resp.data
    assert b"Print / Save PDF" in single_resp.data
    assert b"<script>xss()</script>" not in single_resp.data
    assert b"&lt;script&gt;xss()&lt;/script&gt;" in single_resp.data

    missing_single = client.get("/api/report/report_missing_xyz/export/slides")
    assert missing_single.status_code == 404

    # Consensus slide deck export
    pair_resp = client.get(
        f"/api/report/compare-models/brief?left={left.report_id}&right={right.report_id}&format=slides"
    )
    assert pair_resp.status_code == 200
    assert "consensus-slides-report_slide_a-vs-report_slide_b.html" in pair_resp.headers.get("Content-Disposition", "")
    assert b"MULTI-MODEL CONSENSUS DECK" in pair_resp.data
    assert b"<script>xss()</script>" not in pair_resp.data


# ---------- Feature 2B: Custom Saved Scenario Templates ----------


def test_custom_scenario_templates_crud_and_validation(client):
    # Starts empty
    list0 = client.get("/api/graph/templates")
    assert list0.status_code == 200
    assert list0.get_json()["data"]["templates"] == []

    # Reject missing sources / bad URL / short title
    bad_empty = client.post(
        "/api/graph/templates",
        json={"title": "My Template", "requirement": "Analyze market response."},
    )
    assert bad_empty.status_code == 400

    bad_url = client.post(
        "/api/graph/templates",
        json={
            "title": "Bad URL",
            "requirement": "Analyze market response.",
            "urls": ["ftp://invalid.example.com/file"],
        },
    )
    assert bad_url.status_code == 400

    # Create valid template with doc + public URL
    created_resp = client.post(
        "/api/graph/templates",
        json={
            "title": "Q4 Enterprise Tier Rollout",
            "domain": "pricing",
            "requirement": "Stress-test enterprise and SMB responses to annual billing changes.",
            "urls": ["https://example.org/pricing-notes"],
            "documents": [
                {"filename": "../../evil path/memo.md", "text": "Finance proposes a 15% annual lock discount."},
            ],
        },
    )
    assert created_resp.status_code == 201
    created = created_resp.get_json()["data"]
    tid = created["template_id"]
    assert tid.startswith("tmpl_")
    assert created["documents"][0]["filename"] == "memo.md"
    assert created["urls"] == ["https://example.org/pricing-notes"]

    # List & fetch
    list1 = client.get("/api/graph/templates")
    assert len(list1.get_json()["data"]["templates"]) == 1
    assert list1.get_json()["data"]["templates"][0]["template_id"] == tid

    fetched = client.get(f"/api/graph/templates/{tid}")
    assert fetched.status_code == 200
    assert fetched.get_json()["data"]["title"] == "Q4 Enterprise Tier Rollout"

    # Path traversal rejected
    traversal = client.get("/api/graph/templates/..%2F..%2Fetc%2Fpasswd")
    assert traversal.status_code in {400, 404}

    # Delete
    deleted = client.delete(f"/api/graph/templates/{tid}")
    assert deleted.status_code == 200
    assert client.get(f"/api/graph/templates/{tid}").status_code == 404


def test_slide_deck_preserves_leading_numeric_facts():
    from app.services.slide_deck_exporter import _extract_executive_bullets

    md = (
        "28% of surveyed customers opposed the new pricing plan.\n"
        "1. 42% of enterprise accounts requested a 12-month price lock.\n"
        "- 2026 revenue is expected to decline under the downside scenario.\n"
    )
    bullets = _extract_executive_bullets(md)
    assert bullets == [
        "28% of surveyed customers opposed the new pricing plan.",
        "42% of enterprise accounts requested a 12-month price lock.",
        "2026 revenue is expected to decline under the downside scenario.",
    ]


def test_scenario_template_preserves_extension_and_meters_quota_write(client, monkeypatch):
    from app.services import quota_io

    charged_sizes = []
    original_write_text = quota_io.write_text

    def spy_write_text(path, content):
        charged_sizes.append(len(content.encode("utf-8")))
        return original_write_text(path, content)

    monkeypatch.setattr(quota_io, "write_text", spy_write_text)

    long_filename = ("a" * 120) + ".md"
    resp = client.post(
        "/api/graph/templates",
        json={
            "title": "Long Filename & Quota Test",
            "requirement": "Evaluate enterprise adoption with a long source filename.",
            "documents": [{"filename": long_filename, "text": "Quarterly pricing notes for stakeholders."}],
        },
    )
    assert resp.status_code == 201
    saved = resp.get_json()["data"]
    saved_name = saved["documents"][0]["filename"]
    assert len(saved_name) <= 120
    assert saved_name.endswith(".md")
    assert len(charged_sizes) == 1
    assert charged_sizes[0] > 100
