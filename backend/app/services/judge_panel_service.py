"""AI Judge Panel (Executive Decision Board) service.

Evaluates a completed CrowdLens report from up to 6 distinct analytical lenses
running independently in parallel (Stage 1), optionally conducts a peer
Rebuttal Round (Stage 2), and convenes a Final Chief Judge / Chair synthesis
(Stage 3) to issue a structured Go / Conditional Go / Revise / No-Go ruling.

All judge outputs are strictly grounded in the report's sections, forecast
probabilities, and recorded citations, persisted via quota-metered atomic I/O
alongside the report (`judge_panel.json`), and labeled clearly as simulated
analytical perspectives rather than real-person endorsements or verified
forecasts.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import contextvars
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import quota_io
from .report_agent import Report, ReportManager
from .workflow_execution import WorkflowHalt
from ..utils.llm_client import LLMClient
from ..utils.logger import get_logger

logger = get_logger("crowdlens.judge_panel")

_SAFE_REPORT_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{3,100}$")
_CITATION_TOKEN_RE = re.compile(r"\[([a-zA-Z0-9_.:/-]{3,64})\]")

VERDICT_ORDER = ("go", "conditional_go", "revise", "no_go")
VERDICT_LABELS = {
    "go": "Go",
    "conditional_go": "Conditional Go",
    "revise": "Revise",
    "no_go": "No-Go",
}

HONESTY_NOTICE = (
    "Judge Panel verdicts are simulated multi-lens critiques grounded in this "
    "CrowdLens report and its uploaded sources. They are analytical stress-tests, "
    "not endorsements from real individuals or verified real-world forecasts."
)

# ---------------------------------------------------------------------------
# 6 Built-In Mental-Model Archetype Judges
# ---------------------------------------------------------------------------

BUILT_IN_JUDGES: List[Dict[str, Any]] = [
    {
        "judge_id": "value_moat_allocator",
        "name": "Value & Moat Capital Allocator",
        "short_label": "Moat & Value",
        "code": "J1",
        "lens": "Durable moat, unit economics, margin of safety & long-term compounding",
        "badge_color": "#005DAA",
        "rubric": (
            "Evaluate durable competitive advantage, pricing power, unit economics, "
            "capital efficiency, and margin of safety over a 3-to-5-year horizon. "
            "Penalize fragile growth, unpriced churn risk, and irreversible brand dilution."
        ),
    },
    {
        "judge_id": "first_principles_operator",
        "name": "First-Principles Growth Operator",
        "short_label": "1st Principles",
        "code": "J2",
        "lens": "First-principles product wedge, velocity, asymmetric upside & execution bottlenecks",
        "badge_color": "#D83900",
        "rubric": (
            "Strip away industry convention and evaluate from first principles: "
            "Is there a 10x wedge or asymmetric upside? Where are the real physical, "
            "technical, or distribution bottlenecks, and how fast can the team iterate?"
        ),
    },
    {
        "judge_id": "adversarial_short_seller",
        "name": "Adversarial Short-Seller & Red-Teamer",
        "short_label": "Red-Team Skeptic",
        "code": "J3",
        "lens": "Forensic bear case, hidden incentives, churn traps & 90-day kill scenarios",
        "badge_color": "#B91C1C",
        "rubric": (
            "Act as a forensic bear-case analyst. Expose hidden stakeholder incentives, "
            "over-optimistic assumptions, competitor retaliation, community revolt, "
            "and concrete mechanisms that could derail this plan within 90 days."
        ),
    },
    {
        "judge_id": "customer_gtm_strategist",
        "name": "Customer & GTM Strategist",
        "short_label": "Customer & GTM",
        "code": "J4",
        "lens": "Buyer psychology, switching costs, channel friction & adoption sequencing",
        "badge_color": "#047857",
        "rubric": (
            "Judge through the eyes of actual buyers and end-users: Does the value "
            "proposition overcome switching friction and pricing resistance? Is the "
            "rollout messaging, migration path, and segmentation realistic?"
        ),
    },
    {
        "judge_id": "regulatory_reputational_counsel",
        "name": "Regulatory & Reputational Counsel",
        "short_label": "Legal & Trust",
        "code": "J5",
        "lens": "Statutory compliance, licensing/contract exposure, governance & PR backlash",
        "badge_color": "#6D28D9",
        "rubric": (
            "Audit regulatory enforcement exposure, contractual or licensing obligations, "
            "stakeholder trust erosion, public-relations blowback, and governance gaps "
            "that could trigger formal intervention or lasting reputational damage."
        ),
    },
    {
        "judge_id": "systems_resilience_architect",
        "name": "Systems & Resilience Architect",
        "short_label": "Systems Scale",
        "code": "J6",
        "lens": "Second-order ecosystem effects, operational scale, reversibility & lock-in",
        "badge_color": "#0F766E",
        "rubric": (
            "Evaluate second-order ecosystem dynamics, operational complexity at scale, "
            "two-way-door reversibility vs. irreversible lock-in, and whether fallback "
            "guardrails exist if key assumptions break in production."
        ),
    },
]

JUDGES_BY_ID: Dict[str, Dict[str, Any]] = {j["judge_id"]: j for j in BUILT_IN_JUDGES}

# ---------------------------------------------------------------------------
# 6 Pre-Made Panel Presets
# ---------------------------------------------------------------------------

JUDGE_PANEL_PRESETS: List[Dict[str, Any]] = [
    {
        "preset_id": "product_launch_board",
        "name": "Product Launch Board",
        "tagline": "Moat, 10x wedge, GTM adoption & bear-case stress test",
        "description": (
            "Balanced 4-judge board for launching a new product, major feature, or "
            "platform shift — weighing upside wedge and GTM fit against churn and moat risk."
        ),
        "judge_ids": [
            "value_moat_allocator",
            "first_principles_operator",
            "customer_gtm_strategist",
            "adversarial_short_seller",
        ],
    },
    {
        "preset_id": "pricing_monetization_committee",
        "name": "Pricing & Monetization Committee",
        "tagline": "Margin durability, buyer resistance, churn traps & backlash",
        "description": (
            "Focused 4-judge committee for price hikes, packaging restructures, or "
            "licensing changes — testing revenue retention against defection and trust fallout."
        ),
        "judge_ids": [
            "value_moat_allocator",
            "customer_gtm_strategist",
            "adversarial_short_seller",
            "regulatory_reputational_counsel",
        ],
    },
    {
        "preset_id": "policy_regulatory_tribunal",
        "name": "Policy & Regulatory Tribunal",
        "tagline": "Enforcement friction, compliance exposure & systemic effects",
        "description": (
            "4-judge review for legislation, regulatory guidance, and governance rules "
            "— focusing on enforcement reality, adversarial workarounds, and long-term impact."
        ),
        "judge_ids": [
            "regulatory_reputational_counsel",
            "adversarial_short_seller",
            "systems_resilience_architect",
            "value_moat_allocator",
        ],
    },
    {
        "preset_id": "market_entry_strategy_panel",
        "name": "Market Entry & Expansion Panel",
        "tagline": "Asymmetric upside, moat defense, channel execution & scale",
        "description": (
            "4-judge investment committee for entering a new market, vertical, or "
            "strategic partnership — balancing bold execution with structural resilience."
        ),
        "judge_ids": [
            "first_principles_operator",
            "value_moat_allocator",
            "customer_gtm_strategist",
            "systems_resilience_architect",
        ],
    },
    {
        "preset_id": "crisis_reputation_war_council",
        "name": "Crisis & Reputation War Council",
        "tagline": "Trust recovery, hostile reaction, comms & operational containment",
        "description": (
            "4-judge war council for high-friction announcements, controversies, or "
            "policy reversals — testing worst-case backlash and recovery guardrails."
        ),
        "judge_ids": [
            "regulatory_reputational_counsel",
            "adversarial_short_seller",
            "customer_gtm_strategist",
            "systems_resilience_architect",
        ],
    },
    {
        "preset_id": "full_executive_board",
        "name": "Full 6-Judge Executive Board",
        "tagline": "All 6 analytical lenses for maximum cross-disciplinary scrutiny",
        "description": (
            "Convenes every built-in judge simultaneously for high-stakes decisions "
            "requiring capital, product, GTM, adversarial, legal, and systems sign-off."
        ),
        "judge_ids": [j["judge_id"] for j in BUILT_IN_JUDGES],
    },
]

PRESETS_BY_ID: Dict[str, Dict[str, Any]] = {p["preset_id"]: p for p in JUDGE_PANEL_PRESETS}


class JudgePanelError(ValueError):
    """Raised when a judge panel request is invalid."""


def list_judge_panel_catalog() -> Dict[str, Any]:
    """Return the 6 built-in judges and 6 pre-made presets."""
    return {
        "judges": [dict(j) for j in BUILT_IN_JUDGES],
        "presets": [dict(p) for p in JUDGE_PANEL_PRESETS],
    }


def resolve_judge_selection(
    preset_id: Optional[str] = None,
    judge_ids: Optional[Sequence[str]] = None,
) -> Tuple[Optional[str], List[Dict[str, Any]]]:
    """Validate and resolve the selected preset and 2..6 judge definitions."""
    clean_preset = str(preset_id or "").strip() or None
    if clean_preset and clean_preset not in PRESETS_BY_ID:
        raise JudgePanelError(f"Unknown judge panel preset: {clean_preset}")

    raw_ids: List[str] = []
    if judge_ids is not None:
        if not isinstance(judge_ids, (list, tuple)):
            raise JudgePanelError("judge_ids must be a list of built-in judge IDs.")
        for item in judge_ids:
            jid = str(item or "").strip()
            if jid and jid not in raw_ids:
                raw_ids.append(jid)
    elif clean_preset:
        raw_ids = list(PRESETS_BY_ID[clean_preset]["judge_ids"])
    else:
        clean_preset = "product_launch_board"
        raw_ids = list(PRESETS_BY_ID[clean_preset]["judge_ids"])

    invalid = [jid for jid in raw_ids if jid not in JUDGES_BY_ID]
    if invalid:
        raise JudgePanelError(f"Unknown judge_id(s): {', '.join(invalid)}")
    if len(raw_ids) < 2:
        raise JudgePanelError("Select at least 2 judges to convene a panel.")
    if len(raw_ids) > len(BUILT_IN_JUDGES):
        raise JudgePanelError(f"Select at most {len(BUILT_IN_JUDGES)} judges.")

    selected_set = set(raw_ids)
    ordered = [dict(j) for j in BUILT_IN_JUDGES if j["judge_id"] in selected_set]
    return clean_preset, ordered


def _normalize_score(raw: Any, default: int = 50) -> int:
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return default
    if val <= 1.0 and val > 0.0 and isinstance(raw, float):
        val = val * 100.0
    return max(0, min(100, int(round(val))))


def _normalize_verdict(raw: Any, score: int) -> str:
    text = re.sub(r"[^a-z]+", "_", str(raw or "").strip().lower()).strip("_")
    mapping = {
        "go": "go",
        "approve": "go",
        "approved": "go",
        "ship": "go",
        "proceed": "go",
        "strong_go": "go",
        "conditional_go": "conditional_go",
        "conditional": "conditional_go",
        "conditional_approve": "conditional_go",
        "cautious_go": "conditional_go",
        "approve_with_conditions": "conditional_go",
        "revise": "revise",
        "rework": "revise",
        "hold": "revise",
        "pause": "revise",
        "pivot": "revise",
        "defer": "revise",
        "no_go": "no_go",
        "nogo": "no_go",
        "reject": "no_go",
        "rejected": "no_go",
        "kill": "no_go",
        "stop": "no_go",
        "block": "no_go",
    }
    if text in mapping:
        return mapping[text]
    if score >= 78:
        return "go"
    if score >= 60:
        return "conditional_go"
    if score >= 40:
        return "revise"
    return "no_go"


def _normalize_confidence(raw: Any) -> str:
    val = str(raw or "").strip().lower()
    if val in {"high", "medium", "low"}:
        return val
    return "medium"


def _clip_text(raw: Any, max_chars: int) -> str:
    """Normalize whitespace and clip cleanly at a word boundary with ellipsis if over max_chars."""
    text = re.sub(r"\s+", " ", str(raw or "")).strip()
    if len(text) <= max_chars:
        return text
    cut = text[: max_chars - 1]
    space = cut.rfind(" ")
    if space > max_chars // 2:
        cut = cut[:space]
    return cut.rstrip(" ,;:-([") + "…"


def _clean_str_list(raw: Any, *, max_items: int = 5, max_chars: int = 360) -> List[str]:
    if not isinstance(raw, list):
        return []
    out: List[str] = []
    seen = set()
    for item in raw:
        text = _clip_text(item, max_chars)
        if not text:
            continue
        key = text.lower()
        if key not in seen:
            seen.add(key)
            out.append(text)
        if len(out) >= max_items:
            break
    return out


def report_content_fingerprint(report: Report) -> str:
    """Deterministic SHA-256 fingerprint of a report's content and forecast for panel invalidation."""
    outline = getattr(report, "outline", None)
    sections_payload = []
    if outline and getattr(outline, "sections", None):
        for sec in outline.sections:
            sections_payload.append({
                "title": str(getattr(sec, "title", "") or ""),
                "content": str(getattr(sec, "content", "") or ""),
            })
    packet = {
        "report_id": str(getattr(report, "report_id", "") or ""),
        "title": str(getattr(outline, "title", "") or "") if outline else "",
        "summary": str(getattr(outline, "summary", "") or "") if outline else "",
        "sections": sections_payload,
        "markdown_content": str(getattr(report, "markdown_content", "") or ""),
        "forecast": getattr(report, "forecast", None),
        "evidence_only": bool(getattr(report, "evidence_only", False)),
    }
    encoded = json.dumps(packet, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_report_briefing(report: Report) -> Tuple[str, List[str]]:
    """Build a bounded, evidence-dense briefing of a completed Report plus known citation/section refs."""
    outline = getattr(report, "outline", None)
    title = (outline.title if outline and getattr(outline, "title", None) else None) or f"Report {report.report_id}"
    summary = (outline.summary if outline and getattr(outline, "summary", None) else "") or ""
    requirement = str(getattr(report, "simulation_requirement", "") or "").strip()
    mode = str(getattr(report, "report_mode", "prediction") or "prediction")

    known_refs: List[str] = []
    seen_refs = set()

    def _add_ref(ref: str) -> None:
        cleaned = str(ref or "").strip()
        if cleaned and cleaned.lower() not in seen_refs:
            seen_refs.add(cleaned.lower())
            known_refs.append(cleaned)

    lines: List[str] = [
        f"REPORT TITLE: {title}",
        f"SCENARIO / QUESTION: {requirement[:600]}",
        f"ANALYSIS MODE: {mode} (evidence_only={bool(getattr(report, 'evidence_only', False))})",
    ]
    if summary:
        lines.append(f"EXECUTIVE SUMMARY: {summary[:900]}")

    quality = getattr(report, "quality_score", None)
    if isinstance(quality, dict) and quality.get("score") is not None:
        lines.append(f"AUTOMATED REPORT QUALITY SCORE: {quality.get('score')}/100")

    forecast = getattr(report, "forecast", None)
    if isinstance(forecast, dict) and not getattr(report, "evidence_only", False):
        probs = forecast.get("probabilities")
        if isinstance(probs, list) and probs:
            lines.append("SIMULATED FORECAST PROBABILITIES:")
            for row in probs[:6]:
                if not isinstance(row, dict):
                    continue
                lbl = str(row.get("outcome") or row.get("label") or "Outcome").strip()
                raw_p = float(row.get("probability") or 0.0)
                pct = raw_p * 100.0 if raw_p <= 1.0 else raw_p
                rationale = str(row.get("rationale") or "").strip()[:180]
                suffix = f" — {rationale}" if rationale else ""
                lines.append(f"  - {lbl}: {pct:.1f}%{suffix}")
                _add_ref(lbl)

    sections = list(outline.sections) if outline and getattr(outline, "sections", None) else []
    if sections:
        lines.append("REPORT SECTIONS & EVIDENCE EXCERPTS:")
        for idx, sec in enumerate(sections[:6], 1):
            sec_title = str(getattr(sec, "title", f"Section {idx}") or f"Section {idx}").strip()
            _add_ref(sec_title)
            _add_ref(f"Section {idx}")
            content = str(getattr(sec, "content", "") or "").strip()
            for tok in _CITATION_TOKEN_RE.findall(content):
                _add_ref(tok)
            cards = getattr(sec, "evidence_cards", None) or []
            for card in cards[:8]:
                if isinstance(card, dict):
                    for key in ("source_id", "evidence_id", "document_id", "filename"):
                        if card.get(key):
                            _add_ref(str(card[key]))
            condensed = re.sub(r"\s+", " ", content)[:750]
            lines.append(f"  [Section {idx}: {sec_title}] ({len(cards)} evidence items) {condensed}")
    elif getattr(report, "markdown_content", None):
        md = str(report.markdown_content or "")
        for tok in _CITATION_TOKEN_RE.findall(md):
            _add_ref(tok)
        lines.append("REPORT BODY EXCERPT:")
        lines.append(re.sub(r"\s+", " ", md)[:3200])

    grounding = getattr(report, "source_grounding", None)
    if isinstance(grounding, dict):
        orig = grounding.get("original_sources")
        if isinstance(orig, list) and orig:
            src_labels = []
            for item in orig[:10]:
                if isinstance(item, dict):
                    label = str(item.get("filename") or item.get("document_id") or item.get("source_id") or "").strip()
                    if label:
                        src_labels.append(label)
                        _add_ref(label)
                        if item.get("document_id"):
                            _add_ref(str(item["document_id"]))
            if src_labels:
                lines.append(f"INDEXED SOURCE DOCUMENTS: {', '.join(src_labels)}")

    briefing = "\n".join(lines)[:7200]
    return briefing, known_refs[:60]


def _audit_cited_evidence(cited: List[str], known_refs: List[str]) -> Tuple[List[str], List[str]]:
    """Classify each cited reference as grounded in the report briefing vs. unverified."""
    grounded: List[str] = []
    unverified: List[str] = []
    known_lower = [r.lower() for r in known_refs]
    for item in cited:
        low = item.lower()
        if any(ref in low or low in ref for ref in known_lower):
            grounded.append(item)
        else:
            unverified.append(item)
    return grounded, unverified


def _evaluate_single_judge(
    judge: Dict[str, Any],
    briefing: str,
    known_refs: List[str],
    llm_client_factory: Callable[[], LLMClient],
) -> Dict[str, Any]:
    """Stage 1: Run one judge independently against the report briefing."""
    refs_hint = ", ".join(known_refs[:20]) if known_refs else "Section 1"
    system_prompt = (
        f"You are sitting on an executive AI Decision Board as the '{judge['name']}'.\n"
        f"Analytical Lens: {judge['lens']}\n"
        f"Evaluation Rubric: {judge['rubric']}\n\n"
        "Rules:\n"
        "- Base your critique STRICTLY on the provided CrowdLens report briefing and its cited evidence.\n"
        "- Do NOT claim to be a real living person; speak solely as this analytical role.\n"
        "- Be concrete, candid, and decisive. Avoid generic corporate platitudes.\n"
        "- Respond ONLY with a valid JSON object matching the exact schema requested."
    )
    user_prompt = (
        "Read the CrowdLens report briefing below and return your independent board evaluation.\n\n"
        f"KNOWN REPORT SECTIONS & CITATIONS YOU MAY REFERENCE: {refs_hint}\n\n"
        f"=== REPORT BRIEFING ===\n{briefing}\n=== END BRIEFING ===\n\n"
        "Return ONLY valid JSON with these exact keys:\n"
        "{\n"
        '  "verdict": "go" | "conditional_go" | "revise" | "no_go",\n'
        '  "score": <integer 0-100>,\n'
        '  "confidence": "high" | "medium" | "low",\n'
        '  "core_thesis": "<2-3 crisp sentences delivering your verdict from your specific lens>",\n'
        '  "strengths": ["<concrete grounded strength 1>", "<concrete grounded strength 2>"],\n'
        '  "biggest_blind_spot": "<the single sharpest flaw, hidden risk, or missing evidence from your lens>",\n'
        '  "condition_to_flip": "<the single concrete change or proof that would raise your vote one tier>",\n'
        '  "evidence_cited": ["<exact section title or citation ID from the briefing>"]\n'
        "}"
    )

    client = llm_client_factory()
    raw = client.chat_json(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.35,
        max_tokens=1200,
        max_attempts=2,
    )
    if not isinstance(raw, dict):
        raise ValueError(f"Judge {judge['judge_id']} returned non-object JSON")

    score = _normalize_score(raw.get("score"), default=55)
    verdict = _normalize_verdict(raw.get("verdict"), score)
    cited = _clean_str_list(raw.get("evidence_cited"), max_items=6, max_chars=120)
    grounded, unverified = _audit_cited_evidence(cited, known_refs)

    return {
        "judge_id": judge["judge_id"],
        "name": judge["name"],
        "short_label": judge["short_label"],
        "code": judge["code"],
        "lens": judge["lens"],
        "badge_color": judge["badge_color"],
        "status": "completed",
        "verdict": verdict,
        "verdict_label": VERDICT_LABELS[verdict],
        "score": score,
        "final_verdict": verdict,
        "final_verdict_label": VERDICT_LABELS[verdict],
        "final_score": score,
        "confidence": _normalize_confidence(raw.get("confidence")),
        "core_thesis": _clip_text(raw.get("core_thesis"), 1200),
        "strengths": _clean_str_list(raw.get("strengths"), max_items=4, max_chars=360),
        "biggest_blind_spot": _clip_text(raw.get("biggest_blind_spot"), 700),
        "condition_to_flip": _clip_text(raw.get("condition_to_flip"), 500),
        "evidence_cited": cited,
        "grounded_citations": grounded,
        "unverified_references": unverified,
        "rebuttal": None,
    }


def _run_judge_rebuttal(
    judge_card: Dict[str, Any],
    peer_cards: List[Dict[str, Any]],
    briefing_head: str,
    llm_client_factory: Callable[[], LLMClient],
) -> Dict[str, Any]:
    """Stage 2 (Optional): One judge responds to peer judges and may adjust score/verdict."""
    peers_digest_lines = []
    peer_ids = []
    for peer in peer_cards:
        if peer["judge_id"] == judge_card["judge_id"] or peer.get("status") != "completed":
            continue
        peer_ids.append(peer["judge_id"])
        peers_digest_lines.append(
            f"- {peer['name']} ({peer['judge_id']}): {peer['verdict_label']} ({peer['score']}/100) — "
            f"Thesis: {peer['core_thesis']} | Blind spot flagged: {peer['biggest_blind_spot']}"
        )
    peers_digest = "\n".join(peers_digest_lines)

    system_prompt = (
        f"You are the '{judge_card['name']}' in Stage 2 (Rebuttal Round) of a CrowdLens Decision Board.\n"
        f"Your Stage 1 ruling was {judge_card['verdict_label']} ({judge_card['score']}/100): {judge_card['core_thesis']}\n"
        "Respond directly to the strongest counter-argument from a peer judge. "
        "Adjust your score only if their point genuinely changes your risk/reward calculus; otherwise explain why you hold firm.\n"
        "Return ONLY valid JSON."
    )
    user_prompt = (
        f"REPORT CONTEXT: {briefing_head[:900]}\n\n"
        f"PEER JUDGES' STAGE 1 RULINGS:\n{peers_digest}\n\n"
        "Return ONLY valid JSON with these exact keys:\n"
        "{\n"
        f'  "target_judge_id": "<one of: {", ".join(peer_ids)}>",\n'
        '  "rebuttal_summary": "<2-3 crisp sentences engaging the peer critique and defending or revising your view>",\n'
        '  "revised_score": <integer 0-100>,\n'
        '  "revised_verdict": "go" | "conditional_go" | "revise" | "no_go",\n'
        '  "changed_mind": <boolean>\n'
        "}"
    )

    client = llm_client_factory()
    raw = client.chat_json(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
        max_tokens=700,
        max_attempts=2,
    )
    if not isinstance(raw, dict):
        raise ValueError(f"Rebuttal for {judge_card['judge_id']} returned non-object JSON")

    revised_score = _normalize_score(raw.get("revised_score"), default=judge_card["score"])
    revised_verdict = _normalize_verdict(raw.get("revised_verdict"), revised_score)
    target_id = str(raw.get("target_judge_id") or "").strip()
    if target_id not in peer_ids:
        target_id = peer_ids[0] if peer_ids else ""
    target_name = JUDGES_BY_ID[target_id]["name"] if target_id in JUDGES_BY_ID else target_id
    delta = revised_score - int(judge_card["score"])

    return {
        "target_judge_id": target_id,
        "target_judge_name": target_name,
        "rebuttal_summary": _clip_text(raw.get("rebuttal_summary"), 900),
        "revised_score": revised_score,
        "revised_verdict": revised_verdict,
        "revised_verdict_label": VERDICT_LABELS[revised_verdict],
        "score_delta": delta,
        "changed_mind": bool(raw.get("changed_mind")) or delta != 0 or revised_verdict != judge_card["verdict"],
    }


def _synthesize_chair_ruling(
    judge_cards: List[Dict[str, Any]],
    briefing_head: str,
    enable_rebuttal: bool,
    llm_client_factory: Callable[[], LLMClient],
) -> Dict[str, Any]:
    """Stage 3: Final Chief Judge / Chair synthesizes all scorecards into one decisive ruling."""
    completed = [c for c in judge_cards if c.get("status") == "completed"]
    scores = [int(c["final_score"]) for c in completed]
    weighted_score = int(round(sum(scores) / len(scores))) if scores else 0
    score_spread = (max(scores) - min(scores)) if len(scores) >= 2 else 0

    tally = {k: 0 for k in VERDICT_ORDER}
    for card in completed:
        v = card.get("final_verdict") or card.get("verdict") or "revise"
        if v in tally:
            tally[v] += 1

    active_verdicts = [k for k, cnt in tally.items() if cnt > 0]
    if len(active_verdicts) == 1:
        consensus_level = "unanimous"
    elif score_spread <= 15:
        consensus_level = "aligned"
    elif score_spread <= 30:
        consensus_level = "split"
    else:
        consensus_level = "polarized"

    board_digest_lines = []
    for c in completed:
        rebuttal_note = ""
        if enable_rebuttal and isinstance(c.get("rebuttal"), dict):
            rb = c["rebuttal"]
            rebuttal_note = (
                f" | Rebuttal vs {rb.get('target_judge_name')}: {rb.get('rebuttal_summary')} "
                f"(Shift: {rb.get('score_delta'):+d} -> {rb.get('revised_score')}/100 {rb.get('revised_verdict_label')})"
            )
        board_digest_lines.append(
            f"- {c['name']}: Final {c['final_verdict_label']} ({c['final_score']}/100, conf={c['confidence']}) | "
            f"Thesis: {c['core_thesis']} | Blind Spot: {c['biggest_blind_spot']} | "
            f"Condition to Flip: {c['condition_to_flip']}{rebuttal_note}"
        )

    system_prompt = (
        "You are the Final Chief Judge (Board Chair) synthesizing an independent panel of analytical judges "
        "who just audited a CrowdLens scenario report.\n"
        "Your job is to weigh every judge's score, expose the sharpest real fault line, and deliver a clear, "
        "actionable final executive ruling with concrete shipping/decision conditions.\n"
        "Respond ONLY with valid JSON."
    )
    user_prompt = (
        f"REPORT CONTEXT: {briefing_head[:1200]}\n\n"
        f"PANEL TALLY: Go={tally['go']}, Conditional Go={tally['conditional_go']}, "
        f"Revise={tally['revise']}, No-Go={tally['no_go']} | Mean Score={weighted_score}/100 | Spread={score_spread} pts\n\n"
        f"INDIVIDUAL JUDGE SCORECARDS:\n{chr(10).join(board_digest_lines)}\n\n"
        "Return ONLY valid JSON with these exact keys:\n"
        "{\n"
        '  "final_verdict": "go" | "conditional_go" | "revise" | "no_go",\n'
        '  "headline": "<concise 8-14 word ruling headline>",\n'
        '  "executive_ruling": "<3-5 sharp sentences combining the report evidence and the board\'s verdicts into a final recommendation>",\n'
        '  "sharpest_clash": "<2 sentences identifying the core disagreement between the most bullish and most skeptical judges>",\n'
        '  "dissent_summary": "<1-2 sentences summarizing the strongest minority/skeptical warning that leadership must not ignore>",\n'
        '  "conditions_to_ship": ["<concrete testable condition 1>", "<concrete testable condition 2>", "<concrete testable condition 3>"]\n'
        "}"
    )

    client = llm_client_factory()
    raw = client.chat_json(
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.25,
        max_tokens=1200,
        max_attempts=2,
    )
    if not isinstance(raw, dict):
        raise ValueError("Final Chief Judge returned non-object JSON")

    final_verdict = _normalize_verdict(raw.get("final_verdict"), weighted_score)
    return {
        "final_verdict": final_verdict,
        "final_verdict_label": VERDICT_LABELS[final_verdict],
        "weighted_score": weighted_score,
        "score_spread": score_spread,
        "consensus_level": consensus_level,
        "vote_tally": tally,
        "headline": _clip_text(raw.get("headline"), 220)
        or f"Board Ruling: {VERDICT_LABELS[final_verdict]} ({weighted_score}/100)",
        "executive_ruling": _clip_text(raw.get("executive_ruling"), 1800),
        "sharpest_clash": _clip_text(raw.get("sharpest_clash"), 900),
        "dissent_summary": _clip_text(raw.get("dissent_summary"), 700),
        "conditions_to_ship": _clean_str_list(raw.get("conditions_to_ship"), max_items=5, max_chars=400),
    }


def run_judge_panel(
    report: Report,
    *,
    preset_id: Optional[str] = None,
    judge_ids: Optional[Sequence[str]] = None,
    enable_rebuttal: bool = False,
    llm_client_factory: Optional[Callable[[], LLMClient]] = None,
    progress_callback: Optional[Callable[[str, int, str], None]] = None,
    provider_label: Optional[str] = None,
    model_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Execute the multi-stage AI Judge Panel pipeline for a completed Report."""
    started = time.monotonic()
    resolved_preset_id, selected_judges = resolve_judge_selection(preset_id=preset_id, judge_ids=judge_ids)
    factory = llm_client_factory or (lambda: LLMClient(task="report", timeout=120))

    def _emit(stage: str, pct: int, msg: str) -> None:
        if progress_callback:
            try:
                progress_callback(stage, pct, msg)
            except Exception:
                pass

    _emit("briefing", 8, f"Preparing grounded briefing for {len(selected_judges)} judges…")
    briefing, known_refs = build_report_briefing(report)

    # Stage 1: Independent Parallel Judge Scoring
    stage1_end_pct = 50 if enable_rebuttal else 70
    _emit("stage1_judges", 14, f"Convening {len(selected_judges)} judges independently in parallel…")

    results_by_id: Dict[str, Dict[str, Any]] = {}
    errors_by_id: Dict[str, str] = {}
    halt_error: Optional[WorkflowHalt] = None

    with ThreadPoolExecutor(max_workers=min(6, len(selected_judges))) as pool:
        future_map = {}
        for judge in selected_judges:
            ctx = contextvars.copy_context()
            fut = pool.submit(ctx.run, _evaluate_single_judge, judge, briefing, known_refs, factory)
            future_map[fut] = judge

        done_count = 0
        for fut in as_completed(future_map):
            judge = future_map[fut]
            done_count += 1
            try:
                results_by_id[judge["judge_id"]] = fut.result()
            except WorkflowHalt as halt:
                halt_error = halt
                errors_by_id[judge["judge_id"]] = halt.reason
            except Exception as exc:
                logger.warning("Judge %s evaluation failed: %s", judge["judge_id"], exc)
                errors_by_id[judge["judge_id"]] = str(exc)
            pct = 14 + int((done_count / len(selected_judges)) * (stage1_end_pct - 14))
            _emit("stage1_judges", pct, f"Stage 1: {done_count}/{len(selected_judges)} judges scored")

    if halt_error is not None:
        raise halt_error

    ordered_cards: List[Dict[str, Any]] = []
    for judge in selected_judges:
        jid = judge["judge_id"]
        if jid in results_by_id:
            ordered_cards.append(results_by_id[jid])
        else:
            ordered_cards.append({
                "judge_id": jid,
                "name": judge["name"],
                "short_label": judge["short_label"],
                "code": judge["code"],
                "lens": judge["lens"],
                "badge_color": judge["badge_color"],
                "status": "failed",
                "error": errors_by_id.get(jid, "Judge evaluation failed"),
                "verdict": None,
                "verdict_label": "Unavailable",
                "score": None,
                "final_verdict": None,
                "final_verdict_label": "Unavailable",
                "final_score": None,
                "rebuttal": None,
            })

    completed_cards = [c for c in ordered_cards if c["status"] == "completed"]
    if len(completed_cards) < 2:
        first_err = next(iter(errors_by_id.values()), "Fewer than 2 judges succeeded.")
        raise RuntimeError(f"Judge panel could not reach quorum (need >= 2 judges): {first_err}")

    # Stage 2 (Optional): Parallel Rebuttal Round
    rebuttals_completed = 0
    if enable_rebuttal:
        _emit("stage2_rebuttal", 54, f"Rebuttal Round: {len(completed_cards)} judges cross-examining peer critiques…")
        with ThreadPoolExecutor(max_workers=min(6, len(completed_cards))) as pool:
            rb_futures = {}
            for card in completed_cards:
                ctx = contextvars.copy_context()
                fut = pool.submit(ctx.run, _run_judge_rebuttal, card, completed_cards, briefing, factory)
                rb_futures[fut] = card

            rb_done = 0
            for fut in as_completed(rb_futures):
                card = rb_futures[fut]
                rb_done += 1
                try:
                    rb = fut.result()
                    card["rebuttal"] = rb
                    card["final_score"] = rb["revised_score"]
                    card["final_verdict"] = rb["revised_verdict"]
                    card["final_verdict_label"] = rb["revised_verdict_label"]
                    rebuttals_completed += 1
                except WorkflowHalt:
                    raise
                except Exception as exc:
                    logger.warning("Rebuttal failed for judge %s: %s", card["judge_id"], exc)
                    card["rebuttal"] = {"error": str(exc), "score_delta": 0, "changed_mind": False}
                pct = 54 + int((rb_done / len(completed_cards)) * 24)
                _emit("stage2_rebuttal", pct, f"Rebuttal Round: {rb_done}/{len(completed_cards)} responses recorded")

    # Stage 3: Final Chief Judge / Chair Synthesis
    _emit("stage3_chair", 82, "Chief Judge synthesizing all scorecards into final executive ruling…")
    chair = _synthesize_chair_ruling(
        ordered_cards,
        briefing,
        enable_rebuttal=enable_rebuttal,
        llm_client_factory=factory,
    )

    elapsed = round(time.monotonic() - started, 2)
    preset_meta = PRESETS_BY_ID.get(resolved_preset_id) if resolved_preset_id else None
    panel_payload = {
        "report_id": report.report_id,
        "report_fingerprint": report_content_fingerprint(report),
        "simulation_id": report.simulation_id,
        "report_title": (report.outline.title if report.outline and report.outline.title else report.report_id),
        "preset_id": resolved_preset_id,
        "preset_name": preset_meta["name"] if preset_meta else "Custom Judge Selection",
        "judge_ids": [j["judge_id"] for j in selected_judges],
        "enable_rebuttal": bool(enable_rebuttal),
        "stages_completed": 3 if enable_rebuttal else 2,
        "rebuttals_completed": rebuttals_completed,
        "llm_provider": provider_label or report.llm_provider or "configured",
        "llm_model": model_name or report.llm_model or "configured",
        "elapsed_seconds": elapsed,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "chair_ruling": chair,
        "judges": ordered_cards,
        "honesty_notice": HONESTY_NOTICE,
    }
    _emit("completed", 100, f"Board Ruling complete: {chair['final_verdict_label']} ({chair['weighted_score']}/100)")
    return panel_payload


# ---------------------------------------------------------------------------
# Quota-Metered Persistence alongside Report Artifacts
# ---------------------------------------------------------------------------


def _panel_file_path(report_id: str, *, ensure_dir: bool = False) -> Path:
    cleaned = str(report_id or "").strip()
    if not _SAFE_REPORT_ID_RE.match(cleaned):
        raise JudgePanelError("Invalid report_id.")
    reports_root = Path(ReportManager._get_reports_dir()).resolve()
    folder = Path(ReportManager._get_report_folder(cleaned)).resolve()
    if not (folder == reports_root or reports_root in folder.parents):
        raise JudgePanelError("Invalid report path.")
    if ensure_dir:
        folder.mkdir(parents=True, exist_ok=True)
    return folder / "judge_panel.json"


def save_judge_panel(report_id: str, panel: Dict[str, Any]) -> Dict[str, Any]:
    """Persist a completed Judge Panel atomically with storage quota accounting."""
    target = _panel_file_path(report_id, ensure_dir=True)
    quota_io.write_text(str(target), json.dumps(panel, indent=2, ensure_ascii=False))
    return panel


def load_judge_panel(report_id: str, *, report: Optional[Report] = None) -> Optional[Dict[str, Any]]:
    """Load a previously saved Judge Panel for a report, invalidating if report content changed."""
    try:
        target = _panel_file_path(report_id, ensure_dir=False)
    except JudgePanelError:
        return None
    if not target.is_file():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        if report is not None:
            saved_fp = data.get("report_fingerprint")
            if not saved_fp or saved_fp != report_content_fingerprint(report):
                return None
        return data
    except Exception as exc:
        logger.warning("Failed to read judge_panel.json for %s: %s", report_id, exc)
        return None


def delete_judge_panel(report_id: str) -> bool:
    """Remove a saved Judge Panel file if present."""
    target = _panel_file_path(report_id, ensure_dir=False)
    if target.is_file():
        os.unlink(target)
        return True
    return False
