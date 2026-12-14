/**
 * Client-side fallback slide deck HTML generator for Static Demo mode
 * (VITE_DEMO_MODE=true, where there is no live Flask backend).
 * All interpolated values are strictly HTML-escaped; zero external scripts/fonts.
 */

const escHtml = (value) =>
  String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')

const DECK_CSS = `
:root { --bg: #F6F3F2; --surface: #FFFFFF; --ink: #1C1B1B; --muted: #5E5E62; --vermilion: #D83900; --blue: #005DAA; --border: rgba(28,27,27,0.12); }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #141519; color: var(--ink); font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; }
.hud { position: fixed; top: 14px; right: 18px; z-index: 40; display: flex; align-items: center; gap: 8px; background: rgba(13,14,17,0.92); color: #F6F3F2; padding: 7px 12px; border-radius: 10px; font-size: 12px; font-family: ui-monospace, monospace; }
.hud button { border: 1px solid rgba(255,255,255,0.22); background: transparent; color: #FFFFFF; padding: 4px 10px; border-radius: 6px; font-size: 12px; cursor: pointer; font-weight: 600; }
.hud button.primary { background: var(--vermilion); border-color: var(--vermilion); }
.deck { display: flex; flex-direction: column; align-items: center; gap: 24px; padding: 64px 20px 48px; }
.slide { width: min(1120px, 100%); aspect-ratio: 16 / 9; background: var(--surface); border-radius: 14px; padding: 44px 52px; display: flex; flex-direction: column; justify-content: space-between; overflow: hidden; box-shadow: 0 22px 54px rgba(0,0,0,0.34); position: relative; }
.slide.cover { background: #0D0E11; color: #F6F3F2; }
.slide.cover .kicker { color: #FF7A47; }
.slide.cover .muted { color: #B4B7C0; }
.kicker { font-family: ui-monospace, monospace; font-size: 11px; text-transform: uppercase; letter-spacing: 0.14em; color: var(--vermilion); font-weight: 700; margin-bottom: 10px; }
h1 { margin: 0 0 14px; font-size: 36px; line-height: 1.15; letter-spacing: -0.025em; }
h2 { margin: 0 0 12px; font-size: 26px; line-height: 1.2; letter-spacing: -0.02em; }
h3 { margin: 0 0 8px; font-size: 13px; text-transform: uppercase; letter-spacing: 0.08em; font-family: ui-monospace, monospace; color: var(--muted); }
p { margin: 0 0 10px; font-size: 15px; line-height: 1.55; }
.muted { color: var(--muted); font-size: 13px; }
.cols { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.box { padding: 16px 18px; border-radius: 10px; border: 1px solid var(--border); background: #FAF8F7; }
.box.agree { border-left: 4px solid var(--blue); background: #F5F9FF; }
.box.diverge { border-left: 4px solid var(--vermilion); background: #FFF8F5; }
ul, ol { margin: 0; padding-left: 18px; display: flex; flex-direction: column; gap: 7px; font-size: 14px; line-height: 1.45; }
.bar-row { margin-bottom: 10px; }
.bar-head { display: flex; justify-content: space-between; font-size: 13px; font-weight: 600; margin-bottom: 4px; }
.bar-track { height: 10px; border-radius: 999px; background: #E9E6E4; overflow: hidden; }
.bar-fill { height: 100%; background: var(--blue); border-radius: 999px; }
.foot { display: flex; justify-content: space-between; align-items: center; border-top: 1px solid var(--border); padding-top: 10px; font-family: ui-monospace, monospace; font-size: 11px; color: var(--muted); }
.slide.cover .foot { border-top-color: rgba(255,255,255,0.14); color: #9DA2AE; }
@media print {
  @page { size: landscape; margin: 0; }
  html, body { background: #FFFFFF; }
  .hud { display: none !important; }
  .deck { padding: 0; gap: 0; display: block; }
  .slide { width: 100vw; height: 100vh; border-radius: 0; box-shadow: none; page-break-after: always; break-after: page; }
  .slide:last-child { page-break-after: auto; break-after: auto; }
}
`

const DECK_JS = `
(function(){
  var slides = Array.prototype.slice.call(document.querySelectorAll('.slide'));
  var counter = document.getElementById('slide-counter');
  var idx = 0;
  function show(n){
    if (!slides.length) return;
    idx = Math.max(0, Math.min(slides.length - 1, n));
    slides[idx].scrollIntoView({ behavior: 'smooth', block: 'center' });
    if (counter) counter.textContent = (idx + 1) + ' / ' + slides.length;
  }
  document.getElementById('btn-prev').addEventListener('click', function(){ show(idx - 1); });
  document.getElementById('btn-next').addEventListener('click', function(){ show(idx + 1); });
  document.getElementById('btn-print').addEventListener('click', function(){ window.print(); });
  document.addEventListener('keydown', function(e){
    if (e.key === 'ArrowRight' || e.key === ' ') { e.preventDefault(); show(idx + 1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); show(idx - 1); }
    else if (e.key === 'Home') { e.preventDefault(); show(0); }
    else if (e.key === 'End') { e.preventDefault(); show(slides.length - 1); }
  });
})();
`

function wrapDeckHtml(docTitle, slideBodies) {
  const total = slideBodies.length
  const slidesHtml = slideBodies
    .map((s, i) => {
      const cls = s.cover ? 'slide cover' : 'slide'
      return `<section class="${cls}"><div>${s.body}</div><div class="foot"><span>CrowdLens Executive Deck · Static Demo</span><span>${i + 1} / ${total}</span></div></section>`
    })
    .join('\n')
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>${escHtml(docTitle)}</title>
<style>${DECK_CSS}</style>
</head>
<body>
<div class="hud">
  <span id="slide-counter">1 / ${total}</span>
  <button type="button" id="btn-prev">← Prev</button>
  <button type="button" id="btn-next">Next →</button>
  <button type="button" id="btn-print" class="primary">Print / Save PDF</button>
</div>
<main class="deck">${slidesHtml}</main>
<script>${DECK_JS}</script>
</body>
</html>`
}

export function buildDemoReportSlideDeckHtml({ reportId, title, summary, sections = [], forecastRows = [] }) {
  const safeTitle = title || `CrowdLens Report (${reportId || 'demo'})`
  const slides = [
    {
      cover: true,
      body: `<div class="kicker">CrowdLens · Executive Presentation Deck</div>
        <h1>${escHtml(safeTitle)}</h1>
        <p class="muted">${escHtml(summary || 'Graph-grounded scenario stress test generated in CrowdLens.')}</p>
        <p class="muted" style="margin-top:20px;font-family:ui-monospace,monospace;">Report ID: ${escHtml(reportId || 'demo')}</p>`,
    },
  ]

  if (forecastRows.length > 0) {
    const bars = forecastRows
      .slice(0, 6)
      .map(
        (r) => `<div class="bar-row">
          <div class="bar-head"><span>${escHtml(r.outcome || r.label)}</span><span>${escHtml(r.percent || `${r.probability ?? 0}%`)}</span></div>
          <div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, Math.max(2, parseFloat(String(r.percent || r.probability || 0)) || 0))}%"></div></div>
        </div>`
      )
      .join('')
    slides.push({
      body: `<div class="kicker">01 / Forecast Distribution</div>
        <h2>Simulated Scenario Probabilities</h2>
        <div class="box">${bars}</div>
        <p class="muted" style="margin-top:14px;">Probabilities reflect simulated stakeholder dynamics and are not verified real-world forecasts.</p>`,
    })
  }

  sections.slice(0, 4).forEach((sec, idx) => {
    const raw = String(sec.content || sec.summary || '').replace(/[#*_`>]/g, '').trim()
    const excerpt = raw.length > 680 ? `${raw.slice(0, 680).trimEnd()}…` : raw
    slides.push({
      body: `<div class="kicker">Section ${String(idx + 1).padStart(2, '0')}</div>
        <h2>${escHtml(sec.title || `Section ${idx + 1}`)}</h2>
        <div class="box"><p>${escHtml(excerpt || 'Section takeaways recorded in the full CrowdLens report.')}</p></div>`,
    })
  })

  slides.push({
    body: `<div class="kicker">Governance &amp; Honesty Boundaries</div>
      <h2>Review &amp; Provenance Notice</h2>
      <div class="box">
        <p>Every CrowdLens output is an exploratory stakeholder dress rehearsal grounded in uploaded source documents and graph traces. Validate claims against primary source excerpts in Step 4 before acting.</p>
      </div>`,
  })

  return wrapDeckHtml(`${safeTitle} — Executive Slides`, slides)
}

export function buildDemoConsensusSlideDeckHtml(diff) {
  const b = diff?.consensus_brief || {}
  const title = b.title || 'Multi-Model Consensus Deck'
  const modelsText = `${b.models?.left || diff?.left?.llm_model || 'Model A'} vs. ${b.models?.right || diff?.right?.llm_model || 'Model B'}`
  const caveatHtml = (b.scope_caveats || []).length
    ? `<div class="box diverge" style="margin-top:12px;"><h3>Scope Caveats</h3><ul>${b.scope_caveats.map((c) => `<li>${escHtml(c)}</li>`).join('')}</ul></div>`
    : ''

  const slides = [
    {
      cover: true,
      body: `<div class="kicker">CrowdLens · Multi-Model Consensus Deck</div>
        <h1>${escHtml(title)}</h1>
        <p class="muted">${escHtml(modelsText)} · Consensus Score ${escHtml(b.consensus_score ?? diff?.consensus?.score ?? 0)}/100 (${escHtml(b.band_label || '')})</p>`,
    },
    {
      body: `<div class="kicker">01 / Executive Verdict</div>
        <h2>${escHtml(b.band_label || 'Cross-Model Summary')}</h2>
        <div class="box"><p>${escHtml(b.executive_verdict || '')}</p></div>
        ${caveatHtml}`,
    },
    {
      body: `<div class="kicker">02 / Consensus vs. Fault Lines</div>
        <h2>Agreements &amp; Model Divergences</h2>
        <div class="cols">
          <div class="box agree">
            <h3>High-Confidence Agreements</h3>
            <ul>${(b.agreements || []).slice(0, 5).map((a) => `<li><strong>${escHtml(a.title)}:</strong> ${escHtml(a.detail)}</li>`).join('') || '<li>No overlapping signals recorded.</li>'}</ul>
          </div>
          <div class="box diverge">
            <h3>Key Divergences</h3>
            <ul>${(b.divergences || []).slice(0, 5).map((d) => `<li><strong>${escHtml(d.title)}:</strong> ${escHtml(d.detail)}</li>`).join('') || '<li>No major divergences flagged.</li>'}</ul>
          </div>
        </div>`,
    },
    {
      body: `<div class="kicker">03 / Recommended Checks &amp; Boundaries</div>
        <h2>Next Verification Steps</h2>
        <div class="box">
          <ol>${(b.recommended_checks || []).slice(0, 6).map((c) => `<li>${escHtml(c)}</li>`).join('') || '<li>Review primary citations in Step 4.</li>'}</ol>
        </div>
        <p class="muted" style="margin-top:14px;">${escHtml(b.honesty_notice || 'Cross-model agreement is not an independent ground-truth forecast.')}</p>`,
    },
  ]

  return wrapDeckHtml(`${title} — Executive Slides`, slides)
}
