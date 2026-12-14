"""Tests for the AI Judge Panel (Executive Decision Board) service, API, and Slide Deck integration."""

from __future__ import annotations

import time
import pytest

from app import create_app
from app.config import Config
from app.models.task import TaskManager
from app.services import quota_io
from app.services.judge_panel_service import (
    BUILT_IN_JUDGES,
    JUDGE_PANEL_PRESETS,
    load_judge_panel,
    run_judge_panel,
    save_judge_panel,
)
from app.services.report_agent import Report, ReportManager, ReportOutline, ReportSection, ReportStatus


@pytest.fixture
def client(tmp_path, monkeypatch):
    uploads_dir = str(tmp_path / "uploads")
    reports_dir = str(tmp_path / "uploads" / "reports")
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
    monkeypatch.setattr(ReportManager, "REPORTS_DIR", reports_dir)
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def _completed_report(report_id: str = "report_panel_01") -> Report:
    return Report(
        report_id=report_id,
        simulation_id="sim_panel_01",
        graph_id="graph_panel_01",
        simulation_requirement="Evaluate launching a $49/mo Pro tier with 28% renewal increase.",
        status=ReportStatus.COMPLETED,
        outline=ReportOutline(
            title="Project Atlas Pro Pricing Launch Analysis",
            summary="Enterprise accounts favor compliance features while SMB teams threaten churn.",
            sections=[
                ReportSection(
                    title="Pricing Sensitivity & Retention",
                    content="28% of mid-market customers flagged renewal friction [doc_pricing_01].",
                    evidence_cards=[{"source_id": "doc_pricing_01", "filename": "pricing-memo.md"}],
                ),
                ReportSection(
                    title="Enterprise Expansion Wedge",
                    content="Security teams endorsed SSO and audit logs [doc_enterprise_02].",
                    evidence_cards=[{"source_id": "doc_enterprise_02", "filename": "enterprise-notes.md"}],
                ),
            ],
        ),
        markdown_content="# Project Atlas\n\n28% renewal friction [doc_pricing_01].",
        llm_provider="venice",
        llm_model="deepseek-v4-1-flash",
        quality_score={"score": 96.0},
        forecast={
            "status": "completed",
            "probabilities": [
                {"outcome": "Phased rollout with grandfathered SMB tier", "probability": 0.58},
                {"outcome": "Full hike triggers >15% SMB churn", "probability": 0.42},
            ],
        },
        source_grounding={"original_sources": [{"document_id": "doc_pricing_01", "filename": "pricing-memo.md"}]},
    )


class _FakeJudgeLLM:
    """Deterministic stub returning structured JSON for Stage 1, Stage 2 Rebuttal, and Stage 3 Chair."""

    def __init__(self, calls_log: list):
        self._calls_log = calls_log

    def chat_json(self, messages, **kwargs):
        sys_prompt = messages[0]["content"]
        self._calls_log.append(sys_prompt[:80])
        if "Final Chief Judge" in sys_prompt:
            return {
                "final_verdict": "conditional_go",
                "headline": "Conditional Go: Grandfather Legacy SMBs Before Launching Pro Tier",
                "executive_ruling": "The board approves the Pro tier launch conditionally if legacy SMB pricing is locked for 12 months <script>alert(1)</script>.",
                "sharpest_clash": "First-Principles Growth Operator sees a high-margin enterprise wedge while Adversarial Short-Seller warns of rapid mid-market churn.",
                "dissent_summary": "Unmitigated 28% renewal hikes risk coordinated forum backlash.",
                "conditions_to_ship": [
                    "Grandfather existing SMB accounts at current pricing for 12 months.",
                    "Publish clear migration FAQ and self-serve downgrade path before announcement.",
                    "Track 30-day renewal churn cohort before phase-2 rollout.",
                ],
            }
        if "Stage 2 (Rebuttal Round)" in sys_prompt:
            if "Adversarial Short-Seller" in sys_prompt:
                return {
                    "target_judge_id": "first_principles_operator",
                    "rebuttal_summary": "Enterprise upside is real, but ignoring SMB churn ignores 42% downside odds; nudging score up slightly if grandfathering is added.",
                    "revised_score": 48,
                    "revised_verdict": "revise",
                    "changed_mind": True,
                }
            return {
                "target_judge_id": "adversarial_short_seller",
                "rebuttal_summary": "Churn warning is well-grounded in doc_pricing_01, trimming score by 4 points to reflect migration risk.",
                "revised_score": 74,
                "revised_verdict": "conditional_go",
                "changed_mind": True,
            }
        # Stage 1 individual judges
        if "Adversarial Short-Seller" in sys_prompt:
            return {
                "verdict": "no_go",
                "score": 42,
                "confidence": "high",
                "core_thesis": "A 28% renewal jump without grandfathering triggers avoidable mid-market churn.",
                "strengths": ["Clear enterprise demand for SSO [doc_enterprise_02]."],
                "biggest_blind_spot": "Underestimates coordinated community backlash from legacy SMB accounts.",
                "condition_to_flip": "Grandfather existing SMB customers for 12 months.",
                "evidence_cited": ["doc_pricing_01", "Pricing Sensitivity & Retention", "fabricated_ref_999"],
            }
        return {
            "verdict": "go",
            "score": 80,
            "confidence": "medium",
            "core_thesis": "Enterprise willingness to pay justifies the Pro tier wedge with disciplined rollout.",
            "strengths": ["Strong security-team pull in Enterprise Expansion Wedge."],
            "biggest_blind_spot": "Migration messaging for self-serve users needs tightening.",
            "condition_to_flip": "Validate net retention across a 10% pilot cohort.",
            "evidence_cited": ["doc_enterprise_02", "Enterprise Expansion Wedge"],
        }


def test_judge_panel_catalog_has_six_judges_and_six_presets(client):
    resp = client.get("/api/report/judge-panel/presets")
    assert resp.status_code == 200
    data = resp.get_json()["data"]
    assert len(data["judges"]) == 6
    assert len(data["presets"]) == 6
    assert len(BUILT_IN_JUDGES) == 6
    assert len(JUDGE_PANEL_PRESETS) == 6
    full_preset = next(p for p in data["presets"] if p["preset_id"] == "full_executive_board")
    assert len(full_preset["judge_ids"]) == 6


def test_run_judge_panel_fast_2_stage_and_rebuttal_mode(tmp_path, monkeypatch):
    monkeypatch.setattr(ReportManager, "REPORTS_DIR", str(tmp_path / "reports"))
    report = _completed_report("report_service_01")

    # Fast 2-stage (4 judges + 1 Chair = 5 LLM calls)
    calls_fast = []
    panel_fast = run_judge_panel(
        report,
        preset_id="product_launch_board",
        enable_rebuttal=False,
        llm_client_factory=lambda: _FakeJudgeLLM(calls_fast),
    )
    assert len(calls_fast) == 5
    assert panel_fast["stages_completed"] == 2
    assert panel_fast["enable_rebuttal"] is False
    assert panel_fast["chair_ruling"]["final_verdict"] == "conditional_go"
    assert panel_fast["chair_ruling"]["weighted_score"] == 70  # (80*3 + 42) / 4 = 70.5 -> 70
    skeptic = next(j for j in panel_fast["judges"] if j["judge_id"] == "adversarial_short_seller")
    assert "doc_pricing_01" in skeptic["grounded_citations"]
    assert "fabricated_ref_999" in skeptic["unverified_references"]

    # Quota-metered persistence round-trip
    charged = []
    orig_write = quota_io.write_text

    def spy_write(path, content):
        charged.append(len(content.encode("utf-8")))
        return orig_write(path, content)

    monkeypatch.setattr(quota_io, "write_text", spy_write)
    save_judge_panel(report.report_id, panel_fast)
    assert len(charged) == 1 and charged[0] > 500
    reloaded = load_judge_panel(report.report_id)
    assert reloaded is not None
    assert reloaded["chair_ruling"]["final_verdict"] == "conditional_go"

    # Optional 3-stage with Rebuttal Round (3 judges * 2 + 1 Chair = 7 LLM calls)
    calls_rb = []
    panel_rb = run_judge_panel(
        report,
        judge_ids=["value_moat_allocator", "first_principles_operator", "adversarial_short_seller"],
        enable_rebuttal=True,
        llm_client_factory=lambda: _FakeJudgeLLM(calls_rb),
    )
    assert len(calls_rb) == 7
    assert panel_rb["stages_completed"] == 3
    assert panel_rb["rebuttals_completed"] == 3
    skeptic_rb = next(j for j in panel_rb["judges"] if j["judge_id"] == "adversarial_short_seller")
    assert skeptic_rb["rebuttal"]["score_delta"] == 6
    assert skeptic_rb["final_score"] == 48
    assert skeptic_rb["final_verdict"] == "revise"


def test_judge_panel_api_validation_async_execution_and_slide_export(client, monkeypatch):
    report = _completed_report("report_api_panel_01")
    monkeypatch.setattr(
        ReportManager,
        "get_report",
        classmethod(lambda cls, rid: report if rid == report.report_id else None),
    )
    monkeypatch.setattr(Config, "LLM_DEFAULT_PROVIDER", "venice")
    monkeypatch.setattr(Config, "LLM_MODEL_NAME", "deepseek-v4-1-flash")
    monkeypatch.setattr(Config, "LLM_BASE_URL", "https://proxy.private.example/v1")
    monkeypatch.setattr(Config, "LLM_API_KEY", "proxy-active-secret")
    monkeypatch.setenv("VENICE_API_KEY", "other-venice-secret")

    # Initial GET shows exists=False without creating folders
    g0 = client.get(f"/api/report/{report.report_id}/judge-panel")
    assert g0.status_code == 200
    assert g0.get_json()["data"]["exists"] is False

    # Validation checks
    assert client.post(f"/api/report/{report.report_id}/judge-panel/run", json={}).status_code == 400
    assert (
        client.post(
            f"/api/report/{report.report_id}/judge-panel/run",
            json={"confirmed": True, "preset_id": "nonexistent_preset"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/api/report/{report.report_id}/judge-panel/run",
            json={"confirmed": True, "judge_ids": ["value_moat_allocator"]},
        ).status_code
        == 400
    )

    # Stub LLMClient and capture kwargs to prove unified active Config endpoint/key is used (not VENICE_API_KEY override)
    calls = []
    client_inits = []

    def _fake_client_ctor(**kwargs):
        client_inits.append(kwargs)
        return _FakeJudgeLLM(calls)

    monkeypatch.setattr("app.api.report.LLMClient", _fake_client_ctor)

    launch = client.post(
        f"/api/report/{report.report_id}/judge-panel/run",
        json={
            "confirmed": True,
            "preset_id": "pricing_monetization_committee",
            "enable_rebuttal": True,
            "max_requests": 14,
            "max_seconds": 120,
        },
    )
    assert launch.status_code == 202
    launched = launch.get_json()["data"]
    assert launched["preset_id"] == "pricing_monetization_committee"
    assert launched["enable_rebuttal"] is True
    assert len(launched["judge_ids"]) == 4

    # Wait briefly for stubbed background task to finish
    tm = TaskManager()
    for _ in range(60):
        task = tm.get_task(launched["task_id"])
        if task and task.status.value in {"completed", "failed"}:
            break
        time.sleep(0.05)

    assert task is not None and task.status.value == "completed", f"Task failed: {task.error if task else None}"
    assert len(client_inits) > 0
    assert all(
        init["base_url"] == "https://proxy.private.example/v1" and init["api_key"] == "proxy-active-secret"
        for init in client_inits
    )

    # Saved panel loads cleanly on GET
    g1 = client.get(f"/api/report/{report.report_id}/judge-panel")
    assert g1.status_code == 200
    payload = g1.get_json()["data"]
    assert payload["exists"] is True
    assert payload["panel"]["stages_completed"] == 3
    assert payload["panel"]["chair_ruling"]["final_verdict"] == "conditional_go"

    # Slide deck export now automatically includes the Executive Decision Board slide (XSS-escaped!)
    slides_resp = client.get(f"/api/report/{report.report_id}/export/slides")
    assert slides_resp.status_code == 200
    html_text = slides_resp.data.decode("utf-8")
    assert "Executive Decision Board" in html_text
    assert "Conditional Go" in html_text
    assert "<script>alert(1)</script>" not in html_text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_text

    # Mutating the report invalidates the saved verdict in both GET and slide deck export
    report.outline.sections[0].content = "Regenerated section text changing the report conclusions."
    g_stale = client.get(f"/api/report/{report.report_id}/judge-panel")
    assert g_stale.status_code == 200
    assert g_stale.get_json()["data"]["exists"] is False
    assert g_stale.get_json()["data"]["panel"] is None
    slides_stale = client.get(f"/api/report/{report.report_id}/export/slides")
    assert "Executive Decision Board" not in slides_stale.data.decode("utf-8")


def test_workspace_require_resource_maps_judge_panel_to_owning_report(tmp_path):
    from app.services import workspace

    workspace.configure(str(tmp_path / "workspaces.sqlite"))
    try:
        with workspace.workspace_scope("ws-owner"):
            workspace.register("report", "report_ws_01")
            # Owner of report_ws_01 is allowed to access judge_panel:report_ws_01
            workspace.require_resource("judge_panel:report_ws_01")

        with workspace.workspace_scope("ws-other"):
            # Another workspace is denied access to judge_panel:report_ws_01
            with pytest.raises(workspace.WorkspaceDenied):
                workspace.require_resource("judge_panel:report_ws_01")
    finally:
        workspace.configure(None)
