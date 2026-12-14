"""Tests for Phase 5 features:
1. 1-Click Starter Scenarios API (/api/graph/starter-packs*)
2. Auto-Discovery Web Research Seeding (web_discovery + /api/graph/discover-sources)
3. Multi-Model Consensus Briefs (model_diff_service + /api/report/compare-models/brief)
"""

from __future__ import annotations

import pytest

from app import create_app
from app.services.model_diff_service import (
    compare_reports,
    render_consensus_brief_html,
    render_consensus_brief_markdown,
)
from app.services.report_agent import Report, ReportManager, ReportOutline, ReportSection, ReportStatus
from app.services.web_discovery import WebDiscoveryError, discover_web_sources


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTH_ENABLED", "false")
    monkeypatch.setenv("STARTUP_STATUS_CHECK", "false")
    monkeypatch.setenv("GRAPH_BACKEND", "sqlite")
    monkeypatch.setenv("EMBEDDING_PROVIDER", "none")
    monkeypatch.setenv("UPLOAD_FOLDER", str(tmp_path / "uploads"))
    monkeypatch.setenv("CONTROL_DB_PATH", str(tmp_path / "crowdlens.db"))
    monkeypatch.setenv("GRAPH_DB_PATH", str(tmp_path / "graph.db"))
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


# ---------- Feature 1: 1-Click Starter Scenarios ----------


def test_starter_packs_list_and_seed_endpoints(client):
    resp = client.get("/api/graph/starter-packs")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    packs = body["data"]["packs"]
    assert len(packs) == 5
    pack_ids = {p["pack_id"] for p in packs}
    assert "saas_pricing_shock" in pack_ids
    assert "oss_license_change" in pack_ids
    assert all(p["document_count"] >= 1 for p in packs)

    seed_resp = client.get("/api/graph/starter-packs/saas_pricing_shock")
    assert seed_resp.status_code == 200
    seed = seed_resp.get_json()["data"]
    assert seed["pack_id"] == "saas_pricing_shock"
    assert seed["requirement"]
    assert len(seed["documents"]) >= 1
    assert seed["documents"][0]["filename"].endswith(".md")
    assert seed["documents"][0]["size_bytes"] == len(seed["documents"][0]["text"].encode("utf-8"))

    missing_resp = client.get("/api/graph/starter-packs/does_not_exist")
    assert missing_resp.status_code == 404
    assert missing_resp.get_json()["success"] is False


# ---------- Feature 2: Auto-Discovery Web Research Seeding ----------


def test_discover_web_sources_dedupes_filters_and_strips_html(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    def fake_fetcher(url, **kwargs):
        if "hn.algolia.com" in url:
            return {
                "hits": [
                    {
                        "url": "https://example.org/ai-transparency-analysis/",
                        "title": "California SB 942 <em>Transparency</em> Analysis",
                        "points": 210,
                        "num_comments": 88,
                        "created_at": "2026-11-12T10:00:00Z",
                    },
                    {
                        "url": "https://youtube.com/watch?v=blocked",
                        "title": "Blocked video",
                    },
                    {
                        "url": "https://cdn.example.org/banner.png",
                        "title": "Blocked image",
                    },
                    {
                        "url": "http://127.0.0.1:8080/internal",
                        "title": "Blocked non-standard port",
                    },
                    {
                        "url": "https://www.example.org/ai-transparency-analysis",
                        "title": "Duplicate canonical URL",
                    },
                ]
            }
        if "en.wikipedia.org" in url:
            return {
                "query": {
                    "search": [
                        {
                            "title": "Artificial intelligence regulation",
                            "snippet": "Regulatory frameworks for <span class=\"searchmatch\">AI</span> transparency.",
                            "timestamp": "2026-10-05T12:00:00Z",
                        }
                    ]
                }
            }
        raise AssertionError(f"Unexpected URL: {url}")

    result = discover_web_sources("California AI transparency rules", limit=5, fetcher=fake_fetcher)
    assert result["query"] == "California AI transparency rules"
    assert result["providers_used"] == ["articles", "wikipedia"]
    urls = [s["url"] for s in result["sources"]]
    assert urls == [
        "https://example.org/ai-transparency-analysis/",
        "https://en.wikipedia.org/wiki/Artificial_intelligence_regulation",
    ]
    assert "<em>" not in result["sources"][0]["title"]
    assert "<span" not in result["sources"][1]["snippet"]
    assert result["sources"][0]["domain"] == "example.org"
    assert result["sources"][1]["source_kind"] == "wikipedia"


def test_discover_web_sources_validation_and_offline_error(client, monkeypatch):
    bad = client.post("/api/graph/discover-sources", json={"query": "ab"})
    assert bad.status_code == 400
    assert bad.get_json()["success"] is False

    bad_ctrl = client.post("/api/graph/discover-sources", json={"query": "valid\x00query"})
    assert bad_ctrl.status_code == 400

    def always_fail(url, **kwargs):
        raise WebDiscoveryError("network offline")

    with pytest.raises(WebDiscoveryError):
        discover_web_sources("congestion pricing nyc", fetcher=always_fail)

    monkeypatch.setattr(
        "app.api.graph.discover_web_sources",
        lambda q, limit=5: (_ for _ in ()).throw(WebDiscoveryError("offline")),
    )
    resp_502 = client.post("/api/graph/discover-sources", json={"query": "congestion pricing nyc"})
    assert resp_502.status_code == 502
    assert resp_502.get_json()["success"] is False


def test_discover_web_sources_endpoint_success(client, monkeypatch):
    monkeypatch.setattr(
        "app.api.graph.discover_web_sources",
        lambda q, limit=5: {
            "query": q,
            "sources": [
                {
                    "url": "https://example.com/brief",
                    "title": "Sample Policy Brief",
                    "snippet": "Key stakeholder positions.",
                    "domain": "example.com",
                    "source_kind": "article",
                    "published_at": "2026-12-01",
                }
            ],
            "providers_used": ["articles"],
            "warnings": [],
        },
    )
    resp = client.post("/api/graph/discover-sources", json={"query": "EU AI Act compliance", "limit": 4})
    assert resp.status_code == 200
    data = resp.get_json()["data"]
    assert len(data["sources"]) == 1
    assert data["sources"][0]["url"] == "https://example.com/brief"


# ---------- Feature 3: Multi-Model Consensus Briefs ----------


def _make_sample_report(report_id: str, *, provider: str, model: str, title: str, probs, body: str) -> Report:
    return Report(
        report_id=report_id,
        simulation_id="sim_shared_123",
        graph_id="graph_shared_123",
        simulation_requirement="Evaluate enterprise response to seat price increase.",
        status=ReportStatus.COMPLETED,
        outline=ReportOutline(
            title=title,
            summary="Summary of reactions.",
            sections=[ReportSection(title="Stakeholder Reactions", content=body)],
        ),
        markdown_content=f"# {title}\n\n{body}",
        llm_provider=provider,
        llm_model=model,
        quality_score={"score": 96.0},
        timing={"total_seconds": 18.4},
        forecast={
            "status": "completed",
            "probabilities": probs,
        },
    )


def test_consensus_brief_synthesis_and_exports(client, monkeypatch):
    left = _make_sample_report(
        "report_left_a",
        provider="venice",
        model="deepseek-v4-1-flash",
        title="Pricing <script>alert(1)</script> Outlook",
        probs=[
            {"outcome": "Partial concession", "probability": 0.58},
            {"outcome": "Full rollout", "probability": 0.42},
        ],
        body=(
            "Enterprise Buyers strongly support the SLA tier [doc_alpha1]. "
            "Mid-Market Teams oppose the 28% hike and warn of churn [doc_beta2]."
        ),
    )
    right = _make_sample_report(
        "report_right_b",
        provider="minimax",
        model="MiniMax-M3",
        title="Pricing Outlook — Second Model",
        probs=[
            {"outcome": "Partial concession", "probability": 0.52},
            {"outcome": "Full rollout", "probability": 0.48},
        ],
        body=(
            "Enterprise Buyers endorse the dedicated compliance SLA [doc_alpha1]. "
            "Mid-Market Teams welcome negotiated migration credits [doc_gamma3]."
        ),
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

    diff = compare_reports(left.report_id, right.report_id)
    brief = diff["consensus_brief"]
    assert brief["consensus_score"] == diff["consensus"]["score"]
    assert "venice · deepseek-v4-1-flash" in brief["executive_verdict"]
    assert "minimax · MiniMax-M3" in brief["executive_verdict"]
    assert any("Partial concession" in a["title"] for a in brief["agreements"])
    assert any("stakeholder stance shift" in d["title"].lower() for d in brief["divergences"])
    assert brief["recommended_checks"]
    assert "not an independent ground-truth forecast" in brief["honesty_notice"]

    md = render_consensus_brief_markdown(diff)
    assert "# Multi-Model Consensus Brief:" in md
    assert "High-Confidence Agreements" in md
    assert "Key Divergences & Fault Lines" in md
    assert "Partial concession" in md

    html_doc = render_consensus_brief_html(diff)
    assert "<script>alert(1)</script>" not in html_doc
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_doc

    # API endpoint checks (md, html, json, and error validation)
    md_resp = client.get(f"/api/report/compare-models/brief?left={left.report_id}&right={right.report_id}&format=md")
    assert md_resp.status_code == 200
    assert md_resp.content_type == "application/octet-stream"
    assert 'consensus-brief-report_left_a-vs-report_right_b.md' in md_resp.headers.get("Content-Disposition", "")
    assert b"High-Confidence Agreements" in md_resp.data

    html_resp = client.get(f"/api/report/compare-models/brief?left={left.report_id}&right={right.report_id}&format=html")
    assert html_resp.status_code == 200
    assert html_resp.content_type == "application/octet-stream"
    assert 'consensus-brief-report_left_a-vs-report_right_b.html' in html_resp.headers.get("Content-Disposition", "")
    assert b"<script>alert(1)</script>" not in html_resp.data
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in html_resp.data

    json_resp = client.get(f"/api/report/compare-models/brief?left={left.report_id}&right={right.report_id}&format=json")
    assert json_resp.status_code == 200
    assert json_resp.get_json()["data"]["consensus_score"] == diff["consensus"]["score"]

    bad_fmt = client.get(f"/api/report/compare-models/brief?left={left.report_id}&right={right.report_id}&format=pdf")
    assert bad_fmt.status_code == 400

    same_id = client.get(f"/api/report/compare-models/brief?left={left.report_id}&right={left.report_id}&format=md")
    assert same_id.status_code == 400


def test_wikipedia_urls_encode_commas_for_url_parser(monkeypatch):
    from app.utils.url_fetcher import parse_urls

    monkeypatch.delenv("TAVILY_API_KEY", raising=False)

    def fake_fetcher(url, **kwargs):
        if "hn.algolia.com" in url:
            return {"hits": []}
        return {
            "query": {
                "search": [
                    {
                        "title": "Washington, D.C.",
                        "snippet": "Capital of the United States.",
                        "timestamp": "2026-10-05T12:00:00Z",
                    }
                ]
            }
        }

    result = discover_web_sources("Washington DC zoning", limit=3, fetcher=fake_fetcher)
    assert len(result["sources"]) == 1
    wiki_url = result["sources"][0]["url"]
    assert "," not in wiki_url
    assert wiki_url == "https://en.wikipedia.org/wiki/Washington%2C_D.C."
    assert parse_urls(wiki_url) == [wiki_url]


def test_consensus_brief_matches_normalized_modal_key_and_same_model_caveats(monkeypatch):
    left = _make_sample_report(
        "report_norm_a",
        provider="venice",
        model="deepseek-v4-1-flash",
        title="Rerun A",
        probs=[
            {"outcome": "Base case", "probability": 0.20},
            {"outcome": "Upside case", "probability": 0.80},
        ],
        body="Enterprise Buyers endorse the plan [doc_1].",
    )
    right = _make_sample_report(
        "report_norm_b",
        provider="venice",
        model="deepseek-v4-1-flash",
        title="Rerun B",
        probs=[
            {"outcome": "Base scenario", "probability": 0.30},
            {"outcome": "Upside scenario", "probability": 0.70},
        ],
        body="Enterprise Buyers endorse the plan [doc_1].",
    )

    monkeypatch.setattr(
        ReportManager,
        "get_report",
        classmethod(lambda cls, rid: left if rid == left.report_id else (right if rid == right.report_id else None)),
    )
    monkeypatch.setattr(
        "app.services.model_diff_service._load_simulation_stakeholder_names",
        lambda sim_id: ["Enterprise Buyers"],
    )

    diff = compare_reports(left.report_id, right.report_id)
    brief = diff["consensus_brief"]

    # Normalized modal lookup uses upside (80% & 70% -> 75.0%), NOT base (20% & 30% -> 25.0%)
    modal_item = next(a for a in brief["agreements"] if a["category"] == "forecast")
    assert "75.0%" in modal_item["detail"]
    assert "25.0%" not in modal_item["detail"]

    # Same-model caveats preserved in payload, Markdown, and HTML
    assert brief["comparison_kind"] == "same_model_rerun"
    assert "Same-Model Rerun" in brief["title"]
    assert "Same-Model Rerun" in brief["band_label"]
    assert "Cross-Model Consensus" not in brief["band_label"]
    assert any("Same-model rerun" in c for c in brief["scope_caveats"])

    md = render_consensus_brief_markdown(diff)
    assert "## Comparison Scope Caveats" in md
    assert "Same-model rerun" in md

    html_doc = render_consensus_brief_html(diff)
    assert "Comparison Scope Caveats" in html_doc
    assert "Same-model rerun" in html_doc

