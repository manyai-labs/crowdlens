"""Executive Slide Deck (.html / Print-to-PDF) exporter.

Generates self-contained, zero-external-dependency, keyboard-navigable
Swiss Optical Studio presentation decks (6-8 landscape slides) for:
  1. Multi-Model Consensus Briefs (`render_consensus_slide_deck_html`)
  2. Single CrowdLens Reports (`render_report_slide_deck_html`)

Every user- or model-supplied string is strictly HTML-escaped (`html.escape`)
for XSS safety. Includes `@media print` landscape `@page` rules so Chrome/Edge
"Print -> Save as PDF" outputs a crisp boardroom PDF deck in 1 click.
"""

from __future__ import annotations

import html
import re
from typing import Any, Dict, List, Optional

from .model_diff_service import build_consensus_brief

_PRISM_MARK_SVG = (
    '<svg viewBox="0 0 64 64" width="28" height="28" fill="none" aria-hidden="true">'
    '<path d="M 32 19.04 C 38.68 21.89 43.99 27.20 46.84 33.88 C 43.99 40.56 38.68 45.87 32 48.72 '
    'C 25.32 45.87 20.01 40.56 17.16 33.88 C 20.01 27.20 25.32 21.89 32 19.04 Z" fill="#FF4500"/>'
    '<path d="M 15.38 17.38 C 24.64 15.56 34.19 18.47 40.86 25.14 C 47.53 31.81 50.44 41.36 48.62 50.62 '
    'C 39.36 52.44 29.81 49.53 23.14 42.86 C 16.47 36.19 13.56 26.64 15.38 17.38 Z" '
    'stroke="#F8F8F6" stroke-width="3.6" stroke-linejoin="round"/>'
    '<path d="M 48.62 17.38 C 50.44 26.64 47.53 36.19 40.86 42.86 C 34.19 49.53 24.64 52.44 15.38 50.62 '
    'C 13.56 41.36 16.47 31.81 23.14 25.14 C 29.81 18.47 39.36 15.56 48.62 17.38 Z" '
    'stroke="#F8F8F6" stroke-width="3.6" stroke-linejoin="round"/>'
    '<circle cx="32" cy="9.8" r="3.4" fill="#F8F8F6"/>'
    '<circle cx="9.8" cy="38.2" r="3.4" fill="#F8F8F6"/>'
    '<circle cx="54.2" cy="38.2" r="3.4" fill="#F8F8F6"/>'
    "</svg>"
)

_MD_STRIP_RE = re.compile(r"[`*_#>]+")
_LIST_MARKER_RE = re.compile(r"^(?:(?:[-*•]+|\d{1,2}[.)])\s+)+")


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""))


def _extract_executive_bullets(markdown_text: str, *, max_items: int = 5, max_chars: int = 230) -> List[str]:
    """Extract clean, bounded bullet/sentence takeaways from a Markdown report section."""
    bullets: List[str] = []
    for raw_line in str(markdown_text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("|") or line.startswith("---"):
            continue
        cleaned = _LIST_MARKER_RE.sub("", line)
        cleaned = _MD_STRIP_RE.sub("", cleaned).strip()
        if len(cleaned) < 24:
            continue
        if len(cleaned) > max_chars:
            cut = cleaned[: max_chars - 1]
            sp = cut.rfind(" ")
            cleaned = (cut[:sp] if sp > max_chars // 2 else cut).rstrip(" ,;:-") + "…"
        bullets.append(cleaned)
        if len(bullets) >= max_items:
            break
    return bullets


def _wrap_slide_deck_html(title: str, subtitle: str, slides_html: List[str]) -> str:
    total = len(slides_html)
    rendered_slides = []
    for idx, inner in enumerate(slides_html, 1):
        active_cls = " is-active" if idx == 1 else ""
        rendered_slides.append(
            f'<section class="slide{active_cls}" data-slide="{idx}" aria-label="Slide {idx} of {total}">'
            f"{inner}"
            f'<footer class="slide-foot"><span>CrowdLens · Swiss Optical Studio Deck</span>'
            f'<span class="mono">{idx:02d} / {total:02d}</span></footer>'
            "</section>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{_esc(title)}</title>
<style>
  :root {{
    --canvas: #FCF9F8;
    --surface: #FFFFFF;
    --obsidian: #0D0E11;
    --ink: #1C1B1B;
    --muted: #5E5E62;
    --blue: #005DAA;
    --blue-bg: #D4E3FF;
    --verm: #D83900;
    --verm-bg: #FFDBD1;
    --border: rgba(28, 27, 27, 0.11);
  }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; padding: 0; background: #141519; color: var(--ink); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }}
  .deck-stage {{ min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 24px 20px 88px; gap: 20px; }}
  .slide {{
    display: none;
    width: min(1160px, 100%);
    min-height: 650px;
    background-color: var(--canvas);
    background-size: 32px 32px;
    background-image:
      linear-gradient(to right, rgba(28,27,27,0.032) 1px, transparent 1px),
      linear-gradient(to bottom, rgba(28,27,27,0.032) 1px, transparent 1px);
    border-radius: 16px;
    box-shadow: 0 24px 64px rgba(0, 0, 0, 0.42);
    padding: 40px 48px 28px;
    flex-direction: column;
    justify-content: space-between;
    position: relative;
    overflow: hidden;
  }}
  .slide.is-active {{ display: flex; }}
  .slide.cover {{
    background: var(--obsidian);
    color: #F8F8F6;
    border: 1px solid rgba(255,255,255,0.10);
  }}
  .slide.cover .slide-foot {{ color: rgba(248,248,246,0.55); border-top-color: rgba(255,255,255,0.12); }}
  .cover-brand {{ display: flex; align-items: center; gap: 12px; font-weight: 700; font-size: 16px; letter-spacing: -0.01em; }}
  .cover-body {{ margin: auto 0; max-width: 880px; }}
  .eyebrow {{ font-family: ui-monospace, Menlo, monospace; font-size: 12px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: #FF784E; margin-bottom: 14px; display: inline-block; }}
  .slide:not(.cover) .eyebrow {{ color: var(--verm); }}
  h1 {{ margin: 0 0 16px; font-size: clamp(28px, 3.8vw, 44px); line-height: 1.12; letter-spacing: -0.025em; }}
  h2 {{ margin: 0 0 18px; font-size: clamp(22px, 2.5vw, 30px); line-height: 1.2; letter-spacing: -0.02em; color: var(--obsidian); }}
  h3 {{ margin: 0 0 10px; font-family: ui-monospace, Menlo, monospace; font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }}
  .lead {{ font-size: 17px; line-height: 1.55; color: #C7C6CA; margin: 0 0 24px; max-width: 780px; }}
  .slide:not(.cover) .lead {{ color: var(--muted); font-size: 16px; }}
  .chip-row {{ display: flex; flex-wrap: wrap; gap: 10px; }}
  .chip {{ font-family: ui-monospace, Menlo, monospace; font-size: 12px; font-weight: 600; padding: 6px 12px; border-radius: 999px; background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.14); color: #F8F8F6; }}
  .chip.blue {{ background: var(--blue-bg); color: #004785; border-color: rgba(0,93,170,0.2); }}
  .chip.verm {{ background: var(--verm-bg); color: #AD2C00; border-color: rgba(216,57,0,0.24); }}
  .slide-content {{ flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 18px; }}
  .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 20px 22px; box-shadow: 0 4px 16px rgba(13,14,17,0.04); }}
  .grid-2 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }}
  .agree {{ border-left: 4px solid var(--blue); background: #FAFCFF; }}
  .diverge {{ border-left: 4px solid var(--verm); background: #FFFCFA; }}
  .caveat {{ border-left: 4px solid #B45309; background: #FFFBEB; color: #78350F; font-size: 14px; }}
  .score-hero {{ display: flex; align-items: baseline; gap: 16px; flex-wrap: wrap; }}
  .score-num {{ font-family: ui-monospace, Menlo, monospace; font-size: 54px; font-weight: 800; color: var(--verm); line-height: 1; }}
  .score-den {{ font-family: ui-monospace, Menlo, monospace; font-size: 18px; color: var(--muted); }}
  ul.clean, ol.clean {{ margin: 0; padding-left: 20px; display: flex; flex-direction: column; gap: 10px; font-size: 15px; line-height: 1.5; }}
  ul.clean li strong {{ display: block; color: var(--ink); margin-bottom: 2px; }}
  ul.clean li span {{ color: var(--muted); font-size: 14px; }}
  .bar-group {{ display: flex; flex-direction: column; gap: 14px; }}
  .bar-row {{ display: flex; flex-direction: column; gap: 5px; }}
  .bar-head {{ display: flex; justify-content: space-between; font-size: 14px; font-weight: 600; }}
  .bar-track {{ height: 12px; border-radius: 999px; background: #EDEAE8; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 999px; }}
  .bar-fill.a {{ background: var(--blue); }}
  .bar-fill.b {{ background: var(--verm); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; background: var(--surface); border-radius: 10px; overflow: hidden; }}
  th, td {{ text-align: left; padding: 10px 14px; border-bottom: 1px solid var(--border); }}
  th {{ font-family: ui-monospace, Menlo, monospace; font-size: 11px; text-transform: uppercase; color: var(--muted); background: #F6F3F2; }}
  .pill {{ display: inline-block; padding: 2px 9px; border-radius: 999px; font-family: ui-monospace, Menlo, monospace; font-size: 11px; font-weight: 700; text-transform: uppercase; }}
  .pill.match {{ background: var(--blue-bg); color: #004785; }}
  .pill.shift {{ background: var(--verm); color: #FFF; }}
  .mono {{ font-family: ui-monospace, Menlo, monospace; }}
  .slide-foot {{ margin-top: 18px; padding-top: 12px; border-top: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--muted); }}
  .honesty {{ font-size: 12px; color: var(--muted); font-style: italic; margin: 0; }}
  .deck-hud {{
    position: fixed;
    bottom: 16px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(13, 14, 17, 0.94);
    border: 1px solid rgba(255,255,255,0.14);
    border-radius: 999px;
    padding: 8px 14px;
    display: flex;
    align-items: center;
    gap: 10px;
    color: #F8F8F6;
    box-shadow: 0 10px 28px rgba(0,0,0,0.4);
    z-index: 50;
  }}
  .hud-btn {{
    border: 1px solid rgba(255,255,255,0.18);
    background: rgba(255,255,255,0.08);
    color: #F8F8F6;
    border-radius: 999px;
    padding: 6px 13px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
  }}
  .hud-btn:hover {{ background: rgba(255,255,255,0.18); }}
  .hud-btn.primary {{ background: var(--verm); border-color: var(--verm); color: #FFF; }}
  .hud-counter {{ font-family: ui-monospace, Menlo, monospace; font-size: 12px; padding: 0 6px; color: #C7C6CA; }}
  @media (max-width: 760px) {{
    .slide {{ padding: 24px 20px 18px; min-height: 540px; }}
    .grid-2 {{ grid-template-columns: 1fr; }}
  }}
  @media print {{
    @page {{ size: landscape; margin: 0; }}
    html, body {{ background: #FFFFFF; }}
    .deck-hud {{ display: none !important; }}
    .deck-stage {{ padding: 0; gap: 0; display: block; }}
    .slide {{
      display: flex !important;
      width: 100vw;
      height: 100vh;
      min-height: 100vh;
      border-radius: 0;
      box-shadow: none;
      page-break-after: always;
      break-after: page;
    }}
  }}
</style>
</head>
<body>
<main class="deck-stage" aria-label="{_esc(subtitle)}">
{''.join(rendered_slides)}
</main>
<nav class="deck-hud" aria-label="Slide deck controls">
  <button type="button" class="hud-btn" id="prev-slide">← Prev</button>
  <span class="hud-counter" id="slide-counter">1 / {total}</span>
  <button type="button" class="hud-btn" id="next-slide">Next →</button>
  <button type="button" class="hud-btn primary" id="print-deck">Print / Save PDF</button>
</nav>
<script>
(function() {{
  const slides = Array.from(document.querySelectorAll('.slide'));
  const counter = document.getElementById('slide-counter');
  let idx = 0;
  function show(next) {{
    idx = Math.max(0, Math.min(slides.length - 1, next));
    slides.forEach((el, i) => el.classList.toggle('is-active', i === idx));
    if (counter) counter.textContent = (idx + 1) + ' / ' + slides.length;
  }}
  document.getElementById('prev-slide')?.addEventListener('click', () => show(idx - 1));
  document.getElementById('next-slide')?.addEventListener('click', () => show(idx + 1));
  document.getElementById('print-deck')?.addEventListener('click', () => window.print());
  document.addEventListener('keydown', (e) => {{
    if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {{ e.preventDefault(); show(idx + 1); }}
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {{ e.preventDefault(); show(idx - 1); }}
    else if (e.key === 'Home') {{ e.preventDefault(); show(0); }}
    else if (e.key === 'End') {{ e.preventDefault(); show(slides.length - 1); }}
  }});
}})();
</script>
</body>
</html>
"""


def render_consensus_slide_deck_html(diff: Dict[str, Any]) -> str:
    """Render a 6-slide Swiss Optical Studio Executive Deck for a Cross-Model Diff."""
    brief = diff.get("consensus_brief") or build_consensus_brief(diff)
    left = diff.get("left") or {}
    right = diff.get("right") or {}
    forecast = diff.get("forecast_comparison") or {}
    stances = diff.get("stance_comparison") or {}
    grounding = diff.get("grounding_comparison") or {}
    sections = diff.get("section_comparison") or {}

    slides: List[str] = []

    # Slide 1: Cover
    eyebrow = "SAME-MODEL RERUN DECK" if brief.get("comparison_kind") == "same_model_rerun" else "MULTI-MODEL CONSENSUS DECK"
    slides.append(
        f'<div class="cover-brand">{_PRISM_MARK_SVG}<span>CrowdLens · Executive Briefing</span></div>'
        f'<div class="cover-body">'
        f'<span class="eyebrow">{eyebrow}</span>'
        f'<h1>{_esc(brief["title"])}</h1>'
        f'<p class="lead">{_esc(brief["band_label"])}</p>'
        f'<div class="chip-row">'
        f'<span class="chip">Model A · {_esc(brief["models"]["left"])}</span>'
        f'<span class="chip">Model B · {_esc(brief["models"]["right"])}</span>'
        f'<span class="chip">Score {brief["consensus_score"]}/100</span>'
        f'</div></div>'
    )

    # Slide 2: Executive Verdict & Scope Caveats
    caveat_box = ""
    if brief.get("scope_caveats"):
        caveat_items = "".join(f"<li>{_esc(c)}</li>" for c in brief["scope_caveats"])
        caveat_box = f'<div class="card caveat"><h3>Comparison Scope Caveats</h3><ul class="clean">{caveat_items}</ul></div>'

    slides.append(
        '<div class="slide-content">'
        '<span class="eyebrow">01 · Executive Verdict</span>'
        f'<div class="score-hero"><span class="score-num">{brief["consensus_score"]}</span>'
        f'<span class="score-den">/ 100</span>'
        f'<span class="chip verm">{_esc(brief["band_label"])}</span></div>'
        f'<div class="card"><p style="margin:0;font-size:17px;line-height:1.6;">{_esc(brief["executive_verdict"])}</p></div>'
        f'{caveat_box}'
        f'<div class="grid-2">'
        f'<div class="card"><h3>Model A · Baseline</h3><strong>{_esc(brief["models"]["left"])}</strong>'
        f'<p style="margin:6px 0 0;color:#5E5E62;font-size:13px;">{_esc(left.get("report_id"))} · Quality {_esc(left.get("quality_score") if left.get("quality_score") is not None else "—")} · {left.get("word_count", 0)} words</p></div>'
        f'<div class="card"><h3>Model B · Comparison</h3><strong>{_esc(brief["models"]["right"])}</strong>'
        f'<p style="margin:6px 0 0;color:#5E5E62;font-size:13px;">{_esc(right.get("report_id"))} · Quality {_esc(right.get("quality_score") if right.get("quality_score") is not None else "—")} · {right.get("word_count", 0)} words</p></div>'
        '</div></div>'
    )

    # Slide 3: High-Confidence Agreements vs Divergences
    agree_items = "".join(
        f'<li><strong>{_esc(item["title"])}</strong><span>{_esc(item["detail"])}</span></li>'
        for item in (brief.get("agreements") or [])[:5]
    ) or "<li><span>No overlapping high-confidence signals recorded.</span></li>"
    div_items = "".join(
        f'<li><strong>{_esc(item["title"])}</strong><span>{_esc(item["detail"])}</span></li>'
        for item in (brief.get("divergences") or [])[:5]
    ) or "<li><span>No major forecast, stance, or grounding divergences flagged.</span></li>"
    slides.append(
        '<div class="slide-content">'
        '<span class="eyebrow">02 · Signal Convergence &amp; Fault Lines</span>'
        '<h2>Where Models Align vs. Diverge</h2>'
        '<div class="grid-2">'
        f'<div class="card agree"><h3>High-Confidence Agreements ({len(brief.get("agreements") or [])})</h3><ul class="clean">{agree_items}</ul></div>'
        f'<div class="card diverge"><h3>Key Divergences &amp; Fault Lines ({len(brief.get("divergences") or [])})</h3><ul class="clean">{div_items}</ul></div>'
        '</div></div>'
    )

    # Slide 4: Forecast Probability Deltas (or Narrative Focus when qualitative)
    if forecast.get("available") and forecast.get("outcomes"):
        bars = []
        for row in forecast["outcomes"][:5]:
            lbl = row.get("label") or row.get("outcome") or "Outcome"
            lp = float(row.get("left_probability") if row.get("left_probability") is not None else (row.get("left_probability_pct") or 0.0))
            rp = float(row.get("right_probability") if row.get("right_probability") is not None else (row.get("right_probability_pct") or 0.0))
            delta = float(row.get("delta_pp") or 0.0)
            bars.append(
                f'<div class="bar-row">'
                f'<div class="bar-head"><span>{_esc(lbl)}</span><span class="mono">A {lp:.1f}% · B {rp:.1f}% ({delta:+.1f} pp)</span></div>'
                f'<div class="bar-track"><div class="bar-fill a" style="width:{max(2.0, min(100.0, lp)):.1f}%"></div></div>'
                f'<div class="bar-track"><div class="bar-fill b" style="width:{max(2.0, min(100.0, rp)):.1f}%"></div></div>'
                '</div>'
            )
        slides.append(
            '<div class="slide-content">'
            '<span class="eyebrow">03 · Forecast Probability Comparison</span>'
            '<h2>Scenario Branch Distribution (Model A vs. Model B)</h2>'
            f'<div class="card"><div class="bar-group">{"".join(bars)}</div></div>'
            '<div class="chip-row">'
            f'<span class="chip blue">Model A · {_esc(brief["models"]["left"])}</span>'
            f'<span class="chip verm">Model B · {_esc(brief["models"]["right"])}</span>'
            '</div></div>'
        )
    else:
        shared_themes = ", ".join((sections.get("shared_themes") or [])[:12]) or "None recorded"
        slides.append(
            '<div class="slide-content">'
            '<span class="eyebrow">03 · Narrative Focus (Qualitative Mode)</span>'
            '<h2>Shared Themes &amp; Structural Focus</h2>'
            f'<div class="card"><h3>Shared Analytical Themes</h3><p style="margin:0;font-size:16px;">{_esc(shared_themes)}</p></div>'
            '</div>'
        )

    # Slide 5: Stakeholder Stance Polarity Matrix
    stance_rows = stances.get("stakeholders") or []
    if stance_rows:
        tr_html = "".join(
            f'<tr><td><strong>{_esc(r.get("entity"))}</strong></td>'
            f'<td>{_esc(r.get("left_stance"))}</td>'
            f'<td>{_esc(r.get("right_stance"))}</td>'
            f'<td><span class="pill {"shift" if r.get("flipped") else "match"}">{"Shifted" if r.get("flipped") else "Aligned"}</span></td></tr>'
            for r in stance_rows[:8]
        )
        slides.append(
            '<div class="slide-content">'
            '<span class="eyebrow">04 · Stakeholder Stance Matrix</span>'
            f'<h2>Stakeholder Polarity ({stances.get("agreed_count", 0)} Aligned · {stances.get("flipped_count", 0)} Shifted)</h2>'
            f'<table><thead><tr><th>Stakeholder</th><th>Model A</th><th>Model B</th><th>Status</th></tr></thead><tbody>{tr_html}</tbody></table>'
            '</div>'
        )

    # Slide 6: Grounding Provenance & Recommended Checks
    jaccard = grounding.get("citation_jaccard")
    jaccard_str = f"{round(float(jaccard) * 100)}%" if jaccard is not None else "N/A"
    shared_cites = ", ".join((grounding.get("shared_citations") or [])[:8]) or "None"
    checks_html = "".join(f"<li>{_esc(c)}</li>" for c in (brief.get("recommended_checks") or []))
    slides.append(
        '<div class="slide-content">'
        '<span class="eyebrow">05 · Provenance &amp; Next Verification Steps</span>'
        '<h2>Source Grounding &amp; Audit Checklist</h2>'
        '<div class="grid-2">'
        f'<div class="card"><h3>Citation Overlap (Jaccard {jaccard_str})</h3>'
        f'<p style="margin:0;font-size:14px;color:#1C1B1B;"><strong>Shared ({len(grounding.get("shared_citations") or [])}):</strong> {_esc(shared_cites)}</p>'
        f'<p style="margin:8px 0 0;font-size:13px;color:#5E5E62;">Model A unique: {len(grounding.get("left_only_citations") or [])} · Model B unique: {len(grounding.get("right_only_citations") or [])}</p></div>'
        f'<div class="card"><h3>Recommended Next Source Checks</h3><ol class="clean">{checks_html}</ol></div>'
        '</div>'
        f'<p class="honesty">{_esc(brief["honesty_notice"])}</p>'
        '</div>'
    )

    return _wrap_slide_deck_html(
        brief["title"],
        "CrowdLens Multi-Model Executive Slide Deck",
        slides,
    )


def render_report_slide_deck_html(report: Any, judge_panel: Optional[Dict[str, Any]] = None) -> str:
    """Render a 5-8 slide Swiss Optical Studio Executive Deck for a single CrowdLens Report."""
    title = (getattr(report, "outline", None) and report.outline.title) or getattr(report, "report_id", "CrowdLens Report")
    summary = (getattr(report, "outline", None) and report.outline.summary) or ""
    requirement = getattr(report, "simulation_requirement", "") or ""
    provider = getattr(report, "llm_provider", "") or "unrecorded"
    model = getattr(report, "llm_model", "") or "unrecorded"
    quality = (getattr(report, "quality_score", None) or {}).get("score")
    mode = "Source-Grounded Analysis" if getattr(report, "evidence_only", False) else "Scenario Analysis Report"

    slides: List[str] = []

    # Slide 1: Cover
    slides.append(
        f'<div class="cover-brand">{_PRISM_MARK_SVG}<span>CrowdLens · Executive Briefing</span></div>'
        f'<div class="cover-body">'
        f'<span class="eyebrow">{_esc(mode)}</span>'
        f'<h1>{_esc(title)}</h1>'
        f'<p class="lead">{_esc(requirement[:260] + ("…" if len(requirement) > 260 else ""))}</p>'
        f'<div class="chip-row">'
        f'<span class="chip">Report · {_esc(getattr(report, "report_id", ""))}</span>'
        f'<span class="chip">Model · {_esc(provider)} / {_esc(model)}</span>'
        f'<span class="chip">Automated Checks · {_esc(quality if quality is not None else "—")}/100</span>'
        f'</div></div>'
    )

    # Slide 2: Executive Summary (+ Forecast distribution if available)
    forecast = getattr(report, "forecast", None) if isinstance(getattr(report, "forecast", None), dict) else {}
    probs = forecast.get("probabilities") if (not getattr(report, "evidence_only", False) and isinstance(forecast.get("probabilities"), list)) else []
    fc_html = ""
    if probs:
        bars = []
        for row in probs[:4]:
            if not isinstance(row, dict):
                continue
            lbl = row.get("outcome") or row.get("label") or "Outcome"
            raw_p = float(row.get("probability") or 0.0)
            pct = raw_p * 100.0 if raw_p <= 1.0 else raw_p
            bars.append(
                f'<div class="bar-row">'
                f'<div class="bar-head"><span>{_esc(lbl)}</span><span class="mono">{pct:.1f}%</span></div>'
                f'<div class="bar-track"><div class="bar-fill a" style="width:{max(2.0, min(100.0, pct)):.1f}%"></div></div>'
                '</div>'
            )
        if bars:
            fc_html = f'<div class="card"><h3>Scenario Probability Readout</h3><div class="bar-group">{"".join(bars)}</div></div>'

    slides.append(
        '<div class="slide-content">'
        '<span class="eyebrow">01 · Executive Summary</span>'
        f'<h2>{_esc(title)}</h2>'
        f'<div class="card"><p style="margin:0;font-size:16px;line-height:1.6;">{_esc(summary or "Review the report sections and verbatim source links for complete evidence details.")}</p></div>'
        f'{fc_html}'
        '</div>'
    )

    # Slides 3..6: Up to 4 section takeaway slides
    sections = list((getattr(report, "outline", None) and report.outline.sections) or [])
    for idx, sec in enumerate(sections[:4], 2):
        bullets = _extract_executive_bullets(getattr(sec, "content", ""), max_items=5)
        bullet_html = "".join(f"<li>{_esc(b)}</li>" for b in bullets) or "<li>See full Markdown or Interactive Web Brief for complete section details.</li>"
        ev_count = len(getattr(sec, "evidence_cards", None) or [])
        slides.append(
            '<div class="slide-content">'
            f'<span class="eyebrow">{idx:02d} · Section Findings</span>'
            f'<h2>{_esc(getattr(sec, "title", f"Section {idx - 1}"))}</h2>'
            f'<div class="card"><ul class="clean">{bullet_html}</ul></div>'
            f'<div class="chip-row"><span class="chip blue">{ev_count} linked evidence item(s)</span></div>'
            '</div>'
        )

    # Optional Executive Board (AI Judge Panel) Ruling Slide if a panel verdict exists
    panel_data = judge_panel
    if panel_data is None and getattr(report, "report_id", None):
        try:
            from .judge_panel_service import load_judge_panel

            panel_data = load_judge_panel(str(report.report_id), report=report)
        except Exception:
            panel_data = None
    if isinstance(panel_data, dict) and isinstance(panel_data.get("chair_ruling"), dict):
        chair = panel_data["chair_ruling"]
        tally = chair.get("vote_tally") or {}
        tally_text = (
            f"Go {tally.get('go', 0)} · Conditional {tally.get('conditional_go', 0)} · "
            f"Revise {tally.get('revise', 0)} · No-Go {tally.get('no_go', 0)}"
        )
        judge_chips = "".join(
            f'<span class="chip">{_esc(j.get("short_label") or j.get("name"))}: '
            f'{_esc(j.get("final_verdict_label") or j.get("verdict_label"))} '
            f'({_esc(j.get("final_score") if j.get("final_score") is not None else "—")}/100)</span>'
            for j in (panel_data.get("judges") or [])[:6]
            if isinstance(j, dict) and j.get("status") == "completed"
        )
        cond_items = "".join(
            f"<li>{_esc(c)}</li>" for c in (chair.get("conditions_to_ship") or [])[:3]
        ) or "<li>Review individual judge conditions in the CrowdLens Judge Panel view.</li>"
        slides.append(
            '<div class="slide-content">'
            '<span class="eyebrow">Executive Decision Board · AI Judge Panel</span>'
            f'<h2>{_esc(chair.get("final_verdict_label") or "Board Ruling")} · {_esc(chair.get("weighted_score", 0))}/100</h2>'
            f'<div class="card"><p style="margin:0 0 8px;font-size:15px;line-height:1.55;">{_esc(chair.get("executive_ruling") or "")}</p>'
            f'<p style="margin:0;font-size:13px;color:#5E5E62;"><strong>Sharpest Clash:</strong> {_esc(chair.get("sharpest_clash") or "See judge scorecards.")}</p></div>'
            f'<div class="card"><h3>Top Conditions to Ship Safely ({_esc(tally_text)})</h3><ol class="clean">{cond_items}</ol></div>'
            f'<div class="chip-row">{judge_chips}</div>'
            '</div>'
        )

    # Final Slide: Provenance & Boundaries
    grounding = getattr(report, "source_grounding", None) or {}
    orig_sources = grounding.get("original_sources") if isinstance(grounding, dict) else []
    src_count = len(orig_sources) if isinstance(orig_sources, list) else 0
    slides.append(
        '<div class="slide-content">'
        '<span class="eyebrow">Provenance &amp; Verification Boundaries</span>'
        '<h2>Auditability &amp; Honest Limits</h2>'
        '<div class="card"><ul class="clean">'
        f'<li><strong>Recorded Source Provenance</strong><span>{src_count} indexed original source record(s) linked to this report.</span></li>'
        '<li><strong>Interactive Evidence Verification</strong><span>Open Step 4 Evidence Review or the Interactive Web Brief (.html) to inspect verbatim source excerpts and SHA-256 hashes.</span></li>'
        '<li><strong>Scope Boundary</strong><span>Simulated stakeholder reactions stress-test plausible responses from your supplied sources; they are not verified real-world forecasts.</span></li>'
        '</ul></div>'
        '</div>'
    )

    return _wrap_slide_deck_html(
        f"Executive Slides: {title}",
        "CrowdLens Report Executive Slide Deck",
        slides,
    )
