<template>
  <div class="judge-panel-page">
    <!-- Top Obsidian Header Bar -->
    <header class="panel-header">
      <div class="header-left">
        <button type="button" class="brand-btn" @click="router.push('/')">
          <BrandMark theme="dark" size="sm" />
        </button>
        <span class="divider">/</span>
        <span class="page-title">AI Judge Panel</span>
      </div>
      <div class="header-right">
        <button
          type="button"
          class="btn-dark-outline"
          @click="router.push({ name: 'Report', params: { reportId } })"
        >
          ← Back to Report
        </button>
        <a
          v-if="!staticDemoMode && panel"
          class="btn-dark-outline"
          :href="reportSlidesUrl"
          :download="`${reportId}-executive-slides.html`"
        >
          Export Slides (.html / PDF)
        </a>
        <button
          type="button"
          class="btn-dark-outline"
          @click="router.push('/')"
        >
          Home
        </button>
      </div>
    </header>

    <main class="panel-main">
      <!-- Report Context Banner -->
      <section class="context-card" aria-label="Report context">
        <div class="context-top">
          <div>
            <span class="eyebrow">Executive Decision Board · Multi-Lens Audit</span>
            <h1 class="context-title">{{ reportTitle || `Report ${reportId}` }}</h1>
          </div>
          <div class="context-actions">
            <span class="meta-chip mono">Report: {{ reportId }}</span>
            <button
              v-if="panel && !staticDemoMode"
              type="button"
              class="btn-outline"
              @click="showConfig = !showConfig"
            >
              {{ showConfig ? 'Hide Panel Setup' : 'Re-Run with Different Preset / Judges' }}
            </button>
          </div>
        </div>
        <p class="context-desc">
          Convene up to 6 independent analytical judges to evaluate this completed report in parallel,
          optionally run a peer Rebuttal Round, and have the Final Chief Judge synthesize a structured Go / Conditional Go / Revise / No-Go ruling.
        </p>
      </section>

      <div v-if="loading" class="state-box">Loading judge panel presets and saved verdicts…</div>
      <div v-else-if="loadError" class="state-box error" role="alert">{{ loadError }}</div>

      <!-- Configuration & Launch Card -->
      <section
        v-if="!loading && !loadError && (showConfig || !panel) && !staticDemoMode"
        class="config-card"
        aria-label="Configure AI Judge Panel"
      >
        <div class="section-head">
          <div>
            <h2>1. Choose a Pre-Made Preset (6 Boards)</h2>
            <p class="muted-note">Pick a ready-made board or customize the individual judges below.</p>
          </div>
          <span class="meta-chip">{{ selectedJudgeIds.length }} of {{ catalogJudges.length }} Judges Selected</span>
        </div>

        <div class="presets-grid" role="group" aria-label="Pre-made judge panel presets">
          <button
            v-for="preset in catalogPresets"
            :key="preset.preset_id"
            type="button"
            class="preset-card"
            :class="{ 'is-active': selectedPresetId === preset.preset_id }"
            :disabled="isRunning"
            @click="applyPreset(preset)"
          >
            <div class="preset-head">
              <span class="preset-name">{{ preset.name }}</span>
              <span class="preset-count mono">{{ preset.judge_ids.length }} judges</span>
            </div>
            <p class="preset-tagline">{{ preset.tagline }}</p>
          </button>
        </div>

        <div class="section-head section-head-spaced">
          <div>
            <h2>2. Active Analytical Judges (Toggle Individual Lenses)</h2>
            <p class="muted-note">Minimum 2 judges required. Every judge scores Stage 1 independently to prevent groupthink.</p>
          </div>
        </div>

        <div class="judges-picker-grid">
          <label
            v-for="judge in catalogJudges"
            :key="judge.judge_id"
            class="judge-pick-card"
            :class="{ 'is-selected': selectedJudgeIds.includes(judge.judge_id) }"
            :style="{ '--judge-accent': judge.badge_color }"
          >
            <div class="judge-pick-top">
              <input
                type="checkbox"
                :value="judge.judge_id"
                :checked="selectedJudgeIds.includes(judge.judge_id)"
                :disabled="isRunning"
                :aria-label="`Toggle judge ${judge.name}`"
                @change="toggleJudge(judge.judge_id)"
              />
              <span class="judge-code mono">{{ judge.code }}</span>
              <span class="judge-pick-name">{{ judge.name }}</span>
            </div>
            <p class="judge-pick-lens">{{ judge.lens }}</p>
          </label>
        </div>

        <p v-if="selectedJudgeIds.length < 2" class="inline-warn" role="status">
          Select at least 2 judges to convene a decision panel.
        </p>

        <!-- Deliberation Mode & Budget Guardrails -->
        <div class="deliberation-bar">
          <div class="mode-toggle-box">
            <label class="rebuttal-toggle-label">
              <input
                v-model="enableRebuttal"
                type="checkbox"
                :disabled="isRunning"
                aria-label="Enable Stage 2 Rebuttal Round"
              />
              <div>
                <strong>Include Stage 2 Rebuttal Round</strong>
                <span class="mode-pill mono">
                  {{ enableRebuttal ? '3-Stage · Judges Cross-Examine & May Revise Scores' : 'Fast 2-Stage (Default) · Parallel Judges → Chief Judge' }}
                </span>
                <p class="muted-note">
                  Estimated calls: <strong>{{ estimatedCalls }}</strong> LLM requests
                  ({{ selectedJudgeIds.length }} Stage 1{{ enableRebuttal ? ` + ${selectedJudgeIds.length} Rebuttal` : '' }} + 1 Chief Judge).
                </p>
              </div>
            </label>
          </div>

          <div class="budget-inputs">
            <label class="field-group">
              <span class="field-label">Max Requests</span>
              <input
                v-model.number="maxRequests"
                type="number"
                :min="estimatedCalls"
                max="40"
                :disabled="isRunning"
                aria-label="Panel Max Requests"
              />
            </label>
            <label class="field-group">
              <span class="field-label">Max Seconds</span>
              <input
                v-model.number="maxSeconds"
                type="number"
                min="30"
                max="600"
                :disabled="isRunning"
                aria-label="Panel Max Seconds"
              />
            </label>
          </div>
        </div>

        <label class="confirm-row">
          <input
            v-model="confirmed"
            type="checkbox"
            :disabled="isRunning"
            aria-label="Authorize AI Judge Panel run"
          />
          <span>
            I explicitly authorize convening <strong>{{ selectedJudgeIds.length }}</strong> judges
            ({{ enableRebuttal ? '3-Stage with Rebuttal Round' : 'Fast 2-Stage' }}, up to
            <strong>{{ maxRequests }}</strong> requests / <strong>{{ maxSeconds }}s</strong>) on the active configured model.
          </span>
        </label>

        <div class="launch-row">
          <button
            type="button"
            class="btn-primary launch-btn"
            :disabled="!canLaunch"
            @click="launchPanel"
          >
            {{ launching ? 'Convening Board…' : isRunning ? 'Judges Deliberating…' : '⚖️ Convene Judge Panel' }}
          </button>
          <span v-if="runError" class="error-inline" role="alert">{{ runError }}</span>
        </div>

        <!-- Live Deliberation Progress -->
        <div v-if="activeTask && isRunning" class="panel-progress-box" role="status">
          <div class="progress-head">
            <strong>Live Board Deliberation</strong>
            <span class="meta-chip chip-accent mono">{{ activeTask.progress || 5 }}% · {{ activeTask.status }}</span>
          </div>
          <div class="bar-track">
            <div class="bar-fill" :style="{ width: `${Math.min(100, Math.max(5, activeTask.progress || 5))}%` }"></div>
          </div>
          <p class="muted-note">{{ activeTask.message || 'Judges are evaluating the report in parallel…' }}</p>
        </div>
      </section>

      <!-- Saved / Completed Board Ruling & Individual Judge Scorecards -->
      <template v-if="panel && panel.chair_ruling">
        <section class="chair-ruling-card" aria-label="Final Chief Judge Ruling">
          <div class="chair-top">
            <div class="verdict-block">
              <span class="eyebrow">Final Chief Judge Synthesis</span>
              <div class="verdict-row">
                <span class="verdict-badge" :class="`verdict-${panel.chair_ruling.final_verdict}`">
                  {{ panel.chair_ruling.final_verdict_label }}
                </span>
                <span class="weighted-score mono">
                  {{ panel.chair_ruling.weighted_score }}<small>/100</small>
                </span>
              </div>
              <h2 class="chair-headline">{{ panel.chair_ruling.headline }}</h2>
            </div>

            <div class="chair-meta-chips">
              <span class="meta-chip">{{ panel.preset_name }}</span>
              <span class="meta-chip mono">
                {{ panel.enable_rebuttal ? '3-Stage · Rebuttal Enabled' : 'Fast 2-Stage' }}
              </span>
              <span class="meta-chip mono">
                Consensus: {{ formatConsensus(panel.chair_ruling.consensus_level) }} (Spread {{ panel.chair_ruling.score_spread }} pts)
              </span>
              <span v-if="panel.elapsed_seconds != null" class="meta-chip mono">
                {{ Number(panel.elapsed_seconds).toFixed(1) }}s · {{ panel.llm_model }}
              </span>
            </div>
          </div>

          <!-- Vote Tally Strip -->
          <div class="tally-strip" aria-label="Board vote tally">
            <div class="tally-pill verdict-go">
              <span class="tally-label">Go</span>
              <span class="tally-val mono">{{ panel.chair_ruling.vote_tally?.go ?? 0 }}</span>
            </div>
            <div class="tally-pill verdict-conditional_go">
              <span class="tally-label">Conditional Go</span>
              <span class="tally-val mono">{{ panel.chair_ruling.vote_tally?.conditional_go ?? 0 }}</span>
            </div>
            <div class="tally-pill verdict-revise">
              <span class="tally-label">Revise</span>
              <span class="tally-val mono">{{ panel.chair_ruling.vote_tally?.revise ?? 0 }}</span>
            </div>
            <div class="tally-pill verdict-no_go">
              <span class="tally-label">No-Go</span>
              <span class="tally-val mono">{{ panel.chair_ruling.vote_tally?.no_go ?? 0 }}</span>
            </div>
          </div>

          <p class="chair-prose">{{ panel.chair_ruling.executive_ruling }}</p>

          <div class="chair-columns">
            <div class="chair-col clash-col">
              <h3>Sharpest Board Clash</h3>
              <p>{{ panel.chair_ruling.sharpest_clash }}</p>
              <div v-if="panel.chair_ruling.dissent_summary" class="dissent-note">
                <strong>Key Minority / Skeptic Warning:</strong> {{ panel.chair_ruling.dissent_summary }}
              </div>
            </div>

            <div class="chair-col conditions-col">
              <h3>Conditions to Ship Safely</h3>
              <ol v-if="panel.chair_ruling.conditions_to_ship?.length" class="conditions-list">
                <li v-for="(cond, idx) in panel.chair_ruling.conditions_to_ship" :key="`cond-${idx}`">
                  {{ cond }}
                </li>
              </ol>
              <p v-else class="muted-note">No additional shipping conditions recorded.</p>
            </div>
          </div>

          <p class="honesty-notice">{{ panel.honesty_notice }}</p>
        </section>

        <!-- Individual Judge Scorecards -->
        <section class="scorecards-section" aria-label="Individual judge scorecards">
          <div class="section-head">
            <h2>Individual Judge Scorecards ({{ panel.judges?.length || 0 }})</h2>
            <span class="muted-note">Each judge independently audited the report from their assigned mental model.</span>
          </div>

          <div class="scorecards-grid">
            <article
              v-for="judge in panel.judges"
              :key="judge.judge_id"
              class="judge-card"
              :style="{ '--judge-accent': judge.badge_color || '#171717' }"
            >
              <div class="judge-card-head">
                <div class="judge-id-group">
                  <span class="judge-code mono">{{ judge.code }}</span>
                  <div>
                    <h3 class="judge-name">{{ judge.name }}</h3>
                    <p class="judge-lens">{{ judge.lens }}</p>
                  </div>
                </div>
                <div v-if="judge.status === 'completed'" class="judge-score-group">
                  <span class="verdict-pill" :class="`verdict-${judge.final_verdict || judge.verdict}`">
                    {{ judge.final_verdict_label || judge.verdict_label }}
                  </span>
                  <span class="judge-score mono">{{ judge.final_score ?? judge.score }}<small>/100</small></span>
                </div>
                <span v-else class="verdict-pill verdict-no_go">Unavailable</span>
              </div>

              <template v-if="judge.status === 'completed'">
                <div class="judge-meta-line mono">
                  <span>Confidence: {{ judge.confidence }}</span>
                  <span v-if="judge.rebuttal && !judge.rebuttal.error">
                    · Stage 1: {{ judge.score }} → Final: {{ judge.final_score }}
                    ({{ formatSignedDelta(judge.rebuttal.score_delta) }})
                  </span>
                </div>

                <p class="judge-thesis">{{ judge.core_thesis }}</p>

                <div v-if="judge.strengths?.length" class="judge-detail-block">
                  <h4>Grounded Strengths</h4>
                  <ul>
                    <li v-for="(s, idx) in judge.strengths" :key="`s-${idx}`">{{ s }}</li>
                  </ul>
                </div>

                <div class="judge-callout blind-spot-box">
                  <h4>Biggest Blind Spot</h4>
                  <p>{{ judge.biggest_blind_spot }}</p>
                </div>

                <div class="judge-callout flip-box">
                  <h4>Condition to Flip Vote</h4>
                  <p>{{ judge.condition_to_flip }}</p>
                </div>

                <!-- Optional Stage 2 Rebuttal Box -->
                <div v-if="judge.rebuttal && !judge.rebuttal.error" class="judge-rebuttal-box">
                  <div class="rebuttal-head">
                    <h4>Stage 2 Rebuttal · vs. {{ judge.rebuttal.target_judge_name }}</h4>
                    <span
                      class="delta-chip mono"
                      :class="judge.rebuttal.score_delta > 0 ? 'delta-up' : judge.rebuttal.score_delta < 0 ? 'delta-down' : 'delta-flat'"
                    >
                      {{ judge.rebuttal.score_delta === 0 ? 'Held Firm' : `${formatSignedDelta(judge.rebuttal.score_delta)} pts` }}
                    </span>
                  </div>
                  <p>{{ judge.rebuttal.rebuttal_summary }}</p>
                </div>

                <!-- Grounded Citations Audit -->
                <div
                  v-if="(judge.grounded_citations?.length || 0) + (judge.unverified_references?.length || 0) > 0"
                  class="citation-audit"
                >
                  <span
                    v-for="(ref, idx) in judge.grounded_citations"
                    :key="`gr-${idx}`"
                    class="cite-chip chip-grounded mono"
                    title="Matched in report sections or source provenance"
                  >
                    ✓ {{ ref }}
                  </span>
                  <span
                    v-for="(ref, idx) in judge.unverified_references"
                    :key="`uv-${idx}`"
                    class="cite-chip chip-unverified mono"
                    title="Reference string not matched verbatim in briefing"
                  >
                    ? {{ ref }}
                  </span>
                </div>
              </template>
              <p v-else class="error-inline">{{ judge.error || 'Judge evaluation did not complete.' }}</p>
            </article>
          </div>
        </section>
      </template>
    </main>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import BrandMark from '../components/BrandMark.vue'
import {
  getJudgePanelPresets,
  getReportJudgePanel,
  getReportSlidesExportUrl,
  runReportJudgePanel,
} from '../api/report'
import { isDemoMode } from '../demo/demoConfig'

const props = defineProps({
  reportId: { type: String, default: '' },
})

const route = useRoute()
const router = useRouter()
const staticDemoMode = isDemoMode(import.meta.env)

const reportId = computed(() => props.reportId || String(route.params.reportId || ''))
const reportSlidesUrl = computed(() =>
  reportId.value ? getReportSlidesExportUrl(reportId.value) : '#'
)

const loading = ref(true)
const loadError = ref('')
const reportTitle = ref('')
const catalogJudges = ref([])
const catalogPresets = ref([])

const selectedPresetId = ref('product_launch_board')
const selectedJudgeIds = ref([])
const enableRebuttal = ref(false)
const maxRequests = ref(8)
const maxSeconds = ref(180)
const confirmed = ref(false)
const showConfig = ref(true)

const launching = ref(false)
const runError = ref('')
const panel = ref(null)
const activeTask = ref(null)

let pollTimer = null
let isUnmounted = false

const estimatedCalls = computed(() => {
  const n = Math.max(2, selectedJudgeIds.value.length)
  return n * (enableRebuttal.value ? 2 : 1) + 1
})

const isRunning = computed(() => {
  const st = String(activeTask.value?.status || '').toLowerCase()
  return st === 'pending' || st === 'processing'
})

const canLaunch = computed(
  () =>
    Boolean(
      !staticDemoMode &&
      !launching.value &&
      !isRunning.value &&
      reportId.value &&
      selectedJudgeIds.value.length >= 2 &&
      confirmed.value
    )
)

watch([selectedJudgeIds, enableRebuttal], () => {
  const recommended = Math.min(40, Math.max(6, estimatedCalls.value + 3))
  if (maxRequests.value < estimatedCalls.value || maxRequests.value < recommended) {
    maxRequests.value = recommended
  }
})

const applyPreset = (preset) => {
  selectedPresetId.value = preset.preset_id
  selectedJudgeIds.value = [...preset.judge_ids]
  runError.value = ''
}

const toggleJudge = (judgeId) => {
  const cur = new Set(selectedJudgeIds.value)
  if (cur.has(judgeId)) {
    cur.delete(judgeId)
  } else {
    cur.add(judgeId)
  }
  const next = Array.from(cur)
  selectedJudgeIds.value = next
  const match = catalogPresets.value.find(
    (p) =>
      p.judge_ids.length === next.length &&
      p.judge_ids.every((id) => cur.has(id))
  )
  selectedPresetId.value = match ? match.preset_id : ''
}

const formatConsensus = (level) => {
  const labels = {
    unanimous: 'Unanimous',
    aligned: 'Aligned',
    split: 'Split',
    polarized: 'Polarized',
  }
  return labels[level] || String(level || 'Evaluated')
}

const formatSignedDelta = (delta) => {
  const n = Number(delta || 0)
  return n > 0 ? `+${n}` : `${n}`
}

const stopPolling = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const refreshPanelState = async () => {
  if (isUnmounted || !reportId.value) return
  try {
    const res = await getReportJudgePanel(reportId.value)
    if (!res?.success || !res.data) return
    reportTitle.value = res.data.report_title || reportTitle.value
    activeTask.value = res.data.active_task || null
    if (res.data.panel) {
      panel.value = res.data.panel
    }
    const st = String(activeTask.value?.status || '').toLowerCase()
    if (st === 'completed') {
      stopPolling()
      showConfig.value = false
      confirmed.value = false
    } else if (st === 'failed' || st === 'cancelled') {
      stopPolling()
      runError.value = activeTask.value?.error || `Judge panel run ended with status: ${st}`
    }
  } catch {
    // ignore transient poll hiccups
  }
}

const startPolling = () => {
  stopPolling()
  pollTimer = setInterval(refreshPanelState, 1800)
}

const launchPanel = async () => {
  if (!canLaunch.value) return
  launching.value = true
  runError.value = ''
  try {
    const res = await runReportJudgePanel(reportId.value, {
      preset_id: selectedPresetId.value || null,
      judge_ids: selectedJudgeIds.value,
      enable_rebuttal: enableRebuttal.value,
      confirmed: true,
      max_requests: Math.max(estimatedCalls.value, Math.min(40, Number(maxRequests.value) || estimatedCalls.value + 3)),
      max_seconds: Math.max(30, Math.min(600, Number(maxSeconds.value) || 180)),
    })
    if (!res?.success || !res.data?.task_id) {
      runError.value = res?.error || 'Could not convene judge panel.'
      return
    }
    activeTask.value = {
      task_id: res.data.task_id,
      status: res.data.status || 'pending',
      progress: 5,
      message: `Convening ${selectedJudgeIds.value.length} judges…`,
    }
    startPolling()
    await refreshPanelState()
  } catch (err) {
    runError.value = err?.response?.data?.error || err?.message || 'Failed to launch AI Judge Panel.'
  } finally {
    launching.value = false
  }
}

onMounted(async () => {
  loading.value = true
  loadError.value = ''
  try {
    const [catalogRes, panelRes] = await Promise.all([
      getJudgePanelPresets(),
      getReportJudgePanel(reportId.value),
    ])
    if (catalogRes?.success && catalogRes.data) {
      catalogJudges.value = catalogRes.data.judges || []
      catalogPresets.value = catalogRes.data.presets || []
      if (catalogPresets.value.length > 0) {
        applyPreset(catalogPresets.value[0])
      }
    }
    if (!panelRes?.success || !panelRes.data) {
      loadError.value = panelRes?.error || 'Could not load report for Judge Panel.'
      return
    }
    reportTitle.value = panelRes.data.report_title || reportId.value
    panel.value = panelRes.data.panel || null
    activeTask.value = panelRes.data.active_task || null
    if (panel.value) {
      showConfig.value = false
    }
    const st = String(activeTask.value?.status || '').toLowerCase()
    if (st === 'pending' || st === 'processing') {
      showConfig.value = true
      startPolling()
    }
  } catch (err) {
    loadError.value = err?.response?.data?.error || err?.message || 'Failed to load AI Judge Panel.'
  } finally {
    loading.value = false
  }
})

onUnmounted(() => {
  isUnmounted = true
  stopPolling()
})
</script>

<style scoped>
.judge-panel-page {
  min-height: 100vh;
  background: #F6F3F2;
  color: #1C1B1B;
  font-family: 'Space Grotesk', 'Inter', system-ui, sans-serif;
}

.mono {
  font-family: 'JetBrains Mono', ui-monospace, monospace;
}

.panel-header {
  position: sticky;
  top: 0;
  z-index: 25;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px 16px;
  padding: 12px 28px;
  background: #0D0E11;
  color: #F6F3F2;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.header-left,
.header-right {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.brand-btn {
  border: none;
  background: transparent;
  padding: 0;
  cursor: pointer;
}

.divider { color: #6B7280; }
.page-title { font-weight: 600; font-size: 0.92rem; color: #E5E7EB; }

.btn-dark-outline {
  display: inline-flex;
  align-items: center;
  padding: 7px 13px;
  border-radius: 7px;
  border: 1px solid rgba(255, 255, 255, 0.22);
  background: transparent;
  color: #F6F3F2;
  font-size: 0.8rem;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
}

.btn-dark-outline:hover {
  border-color: #FFFFFF;
  background: rgba(255, 255, 255, 0.08);
}

.panel-main {
  max-width: 1180px;
  margin: 0 auto;
  padding: 24px 20px 64px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.context-card,
.config-card,
.chair-ruling-card {
  background: #FFFFFF;
  border: 1px solid rgba(28, 27, 27, 0.10);
  border-radius: 12px;
  padding: 22px 24px;
}

.context-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.eyebrow {
  display: inline-block;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: #D83900;
  margin-bottom: 4px;
}

.context-title {
  margin: 0;
  font-size: 1.45rem;
  letter-spacing: -0.02em;
  line-height: 1.25;
}

.context-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.context-desc {
  margin: 10px 0 0;
  color: #5E5E62;
  font-size: 0.88rem;
  line-height: 1.55;
}

.section-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 14px;
}

.section-head h2 {
  margin: 0;
  font-size: 1.02rem;
  letter-spacing: -0.015em;
}

.section-head-spaced {
  margin-top: 22px;
}

.muted-note {
  margin: 3px 0 0;
  color: #5E5E62;
  font-size: 0.82rem;
  line-height: 1.45;
}

.meta-chip {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 6px;
  background: #F3F4F6;
  color: #374151;
  font-size: 0.74rem;
  font-weight: 600;
}

.chip-accent {
  background: #FFF0EA;
  color: #AD2C00;
}

.presets-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.preset-card {
  text-align: left;
  padding: 12px 14px;
  border-radius: 9px;
  border: 1px solid rgba(28, 27, 27, 0.14);
  background: #FAF8F7;
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease, box-shadow 0.15s ease;
}

.preset-card:hover:not(:disabled) {
  border-color: #1C1B1B;
  background: #FFFFFF;
}

.preset-card.is-active {
  border-color: #D83900;
  background: #FFF7F4;
  box-shadow: 0 0 0 2px rgba(216, 57, 0, 0.14);
}

.preset-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}

.preset-name {
  font-weight: 700;
  font-size: 0.85rem;
  color: #1C1B1B;
}

.preset-count {
  font-size: 0.68rem;
  color: #5E5E62;
  background: #FFFFFF;
  border: 1px solid rgba(28, 27, 27, 0.12);
  padding: 2px 6px;
  border-radius: 4px;
  white-space: nowrap;
}

.preset-tagline {
  margin: 0;
  font-size: 0.76rem;
  color: #5E5E62;
  line-height: 1.38;
}

.judges-picker-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.judge-pick-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 11px 13px;
  border-radius: 9px;
  border: 1px solid rgba(28, 27, 27, 0.12);
  border-top: 3px solid var(--judge-accent, #1C1B1B);
  background: #FFFFFF;
  cursor: pointer;
  opacity: 0.66;
  transition: opacity 0.15s ease, box-shadow 0.15s ease;
}

.judge-pick-card.is-selected {
  opacity: 1;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.judge-pick-top {
  display: flex;
  align-items: center;
  gap: 7px;
}

.judge-code {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px 6px;
  border-radius: 4px;
  background: var(--judge-accent, #1C1B1B);
  color: #FFFFFF;
  font-size: 0.68rem;
  font-weight: 700;
}

.judge-pick-name {
  font-size: 0.82rem;
  font-weight: 700;
  color: #1C1B1B;
}

.judge-pick-lens {
  margin: 0;
  font-size: 0.74rem;
  color: #5E5E62;
  line-height: 1.38;
}

.deliberation-bar {
  margin-top: 18px;
  padding: 14px 16px;
  border-radius: 10px;
  background: #FAF8F7;
  border: 1px solid rgba(28, 27, 27, 0.09);
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 14px;
}

.rebuttal-toggle-label {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  cursor: pointer;
}

.rebuttal-toggle-label input {
  margin-top: 3px;
}

.mode-pill {
  display: inline-block;
  margin-left: 8px;
  padding: 2px 7px;
  border-radius: 4px;
  background: #D4E3FF;
  color: #004785;
  font-size: 0.68rem;
  font-weight: 700;
}

.budget-inputs {
  display: flex;
  gap: 10px;
}

.field-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.field-label {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  color: #5E5E62;
}

.field-group input {
  width: 100px;
  padding: 6px 9px;
  border: 1px solid #D1D5DB;
  border-radius: 6px;
  background: #FFFFFF;
  font-size: 0.84rem;
}

.confirm-row {
  margin-top: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.84rem;
  color: #374151;
  cursor: pointer;
}

.launch-row {
  margin-top: 14px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.btn-primary {
  height: 40px;
  padding: 0 20px;
  border: none;
  border-radius: 8px;
  background: #1C1B1B;
  color: #FFFFFF;
  font-weight: 700;
  font-size: 0.86rem;
  cursor: pointer;
}

.btn-primary:hover:not(:disabled) {
  background: #D83900;
}

.btn-primary:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.btn-outline {
  padding: 7px 13px;
  border-radius: 7px;
  border: 1px solid rgba(28, 27, 27, 0.22);
  background: #FFFFFF;
  color: #1C1B1B;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-outline:hover {
  border-color: #1C1B1B;
}

.inline-warn {
  margin: 10px 0 0;
  font-size: 0.8rem;
  color: #B45309;
}

.error-inline {
  font-size: 0.82rem;
  color: #B91C1C;
}

.panel-progress-box {
  margin-top: 14px;
  padding: 13px 15px;
  border-radius: 9px;
  background: #FFFBF7;
  border: 1px solid #FED7AA;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.progress-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 0.86rem;
}

.bar-track {
  height: 8px;
  border-radius: 999px;
  background: #E5E7EB;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #005DAA 0%, #D83900 100%);
  transition: width 0.25s ease;
}

.state-box {
  padding: 28px 20px;
  text-align: center;
  background: #FFFFFF;
  border: 1px dashed #D1D5DB;
  border-radius: 10px;
  color: #4B5563;
  font-size: 0.9rem;
}

.state-box.error {
  color: #B91C1C;
  border-color: #FECACA;
  background: #FEF2F2;
}

/* Final Chief Judge Ruling Card */
.chair-ruling-card {
  border-top: 4px solid #0D0E11;
}

.chair-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 14px;
  margin-bottom: 16px;
}

.verdict-row {
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin: 4px 0 8px;
}

.verdict-badge,
.verdict-pill {
  display: inline-flex;
  align-items: center;
  padding: 4px 12px;
  border-radius: 6px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.78rem;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.verdict-pill {
  padding: 3px 9px;
  font-size: 0.7rem;
}

.verdict-go { background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; }
.verdict-conditional_go { background: #EFF6FF; color: #004785; border: 1px solid #BFDBFE; }
.verdict-revise { background: #FFFBEB; color: #92400E; border: 1px solid #FDE68A; }
.verdict-no_go { background: #FEF2F2; color: #991B1B; border: 1px solid #FECACA; }

.weighted-score {
  font-size: 1.85rem;
  font-weight: 800;
  color: #1C1B1B;
}

.weighted-score small {
  font-size: 0.9rem;
  color: #5E5E62;
  font-weight: 600;
}

.chair-headline {
  margin: 0;
  font-size: 1.2rem;
  letter-spacing: -0.015em;
}

.chair-meta-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  justify-content: flex-end;
}

.tally-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 16px;
}

.tally-pill {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-radius: 8px;
}

.tally-label {
  font-size: 0.78rem;
  font-weight: 600;
}

.tally-val {
  font-size: 1.05rem;
  font-weight: 800;
}

.chair-prose {
  margin: 0 0 16px;
  padding: 14px 16px;
  border-radius: 10px;
  background: #FAF8F7;
  border: 1px solid rgba(28, 27, 27, 0.08);
  font-size: 0.93rem;
  line-height: 1.6;
}

.chair-columns {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 14px;
}

.chair-col {
  padding: 14px 16px;
  border-radius: 10px;
  border: 1px solid rgba(28, 27, 27, 0.10);
}

.clash-col {
  border-left: 3px solid #D83900;
  background: #FFFCFA;
}

.conditions-col {
  border-left: 3px solid #005DAA;
  background: #FAFCFF;
}

.chair-col h3 {
  margin: 0 0 8px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #374151;
}

.chair-col p {
  margin: 0;
  font-size: 0.86rem;
  line-height: 1.5;
}

.dissent-note {
  margin-top: 10px;
  padding-top: 9px;
  border-top: 1px solid rgba(28, 27, 27, 0.08);
  font-size: 0.82rem;
  color: #5E5E62;
  line-height: 1.45;
}

.conditions-list {
  margin: 0;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 0.85rem;
  line-height: 1.45;
}

.honesty-notice {
  margin: 0;
  font-size: 0.75rem;
  color: #5E5E62;
  line-height: 1.45;
}

/* Individual Judge Scorecards */
.scorecards-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.judge-card {
  background: #FFFFFF;
  border: 1px solid rgba(28, 27, 27, 0.10);
  border-top: 4px solid var(--judge-accent, #1C1B1B);
  border-radius: 11px;
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 11px;
}

.judge-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.judge-id-group {
  display: flex;
  align-items: flex-start;
  gap: 9px;
}

.judge-name {
  margin: 0;
  font-size: 0.96rem;
  line-height: 1.25;
}

.judge-lens {
  margin: 2px 0 0;
  font-size: 0.74rem;
  color: #5E5E62;
  line-height: 1.35;
}

.judge-score-group {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
  flex-shrink: 0;
}

.judge-score {
  font-size: 1.15rem;
  font-weight: 800;
}

.judge-score small {
  font-size: 0.72rem;
  color: #5E5E62;
}

.judge-meta-line {
  font-size: 0.71rem;
  color: #5E5E62;
}

.judge-thesis {
  margin: 0;
  font-size: 0.87rem;
  line-height: 1.55;
  color: #1C1B1B;
}

.judge-detail-block h4,
.judge-callout h4,
.judge-rebuttal-box h4 {
  margin: 0 0 5px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.68rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #4B5563;
}

.judge-detail-block ul {
  margin: 0;
  padding-left: 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 0.82rem;
  color: #374151;
}

.judge-callout {
  padding: 10px 12px;
  border-radius: 8px;
  font-size: 0.82rem;
  line-height: 1.45;
}

.judge-callout p {
  margin: 0;
}

.blind-spot-box {
  background: #FFF8F5;
  border: 1px solid #FED7AA;
}

.flip-box {
  background: #F4F9FF;
  border: 1px solid #BFDBFE;
}

.judge-rebuttal-box {
  padding: 10px 12px;
  border-radius: 8px;
  background: #FAF8F7;
  border: 1px solid rgba(28, 27, 27, 0.10);
  font-size: 0.81rem;
  line-height: 1.45;
}

.judge-rebuttal-box p {
  margin: 0;
}

.rebuttal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 5px;
}

.rebuttal-head h4 {
  margin: 0;
}

.delta-chip {
  padding: 2px 7px;
  border-radius: 4px;
  font-size: 0.68rem;
  font-weight: 700;
}

.delta-up { background: #ECFDF5; color: #065F46; }
.delta-down { background: #FEF2F2; color: #991B1B; }
.delta-flat { background: #F3F4F6; color: #4B5563; }

.citation-audit {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding-top: 6px;
  border-top: 1px solid rgba(28, 27, 27, 0.07);
}

.cite-chip {
  padding: 2px 7px;
  border-radius: 4px;
  font-size: 0.67rem;
}

.chip-grounded {
  background: #ECFDF5;
  color: #065F46;
}

.chip-unverified {
  background: #FFFBEB;
  color: #92400E;
}

@media (max-width: 900px) {
  .presets-grid,
  .judges-picker-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .chair-columns,
  .scorecards-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .panel-header {
    padding: 10px 14px;
  }
  .panel-main {
    padding: 16px 12px 48px;
  }
  .presets-grid,
  .judges-picker-grid {
    grid-template-columns: 1fr;
  }
  .tally-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
