<template>
  <div class="model-compare">
    <header class="compare-header">
      <div class="header-left">
        <button type="button" class="brand-btn" @click="router.push('/')"><BrandMark theme="dark" size="sm" /></button>
        <span class="divider">/</span>
        <span class="page-title">Cross-Model Diff</span>
      </div>
      <div class="header-right">
        <button type="button" class="btn-outline" @click="router.push('/')">← Home</button>
        <button type="button" class="btn-outline" @click="router.push('/simulation/compare')">
          Branch Diff
        </button>
        <button
          v-if="!staticDemoMode && providers.length > 0 && leftId"
          type="button"
          class="btn-accent"
          @click="showRunDrawer = !showRunDrawer"
        >
          {{ showRunDrawer ? 'Hide Runner' : '+ Run Second Model' }}
        </button>
      </div>
    </header>

    <main class="compare-main">
      <!-- Report Picker Bar -->
      <section class="picker-card" aria-label="Report selection">
        <div class="picker-grid">
          <label class="picker-field">
            <span class="field-label">Report A (Baseline / Model 1)</span>
            <select v-model="leftId" aria-label="Report A">
              <option value="" disabled>Select first report…</option>
              <option v-for="item in candidates" :key="item.report_id" :value="item.report_id">
                {{ formatCandidateOption(item) }}
              </option>
            </select>
          </label>

          <button
            type="button"
            class="swap-btn"
            title="Swap Report A and Report B"
            :disabled="!leftId || !rightId"
            @click="swapReports"
          >
            ⇄
          </button>

          <label class="picker-field">
            <span class="field-label">Report B (Comparison / Model 2)</span>
            <select v-model="rightId" aria-label="Report B">
              <option value="" disabled>Select second report…</option>
              <option v-for="item in candidates" :key="item.report_id" :value="item.report_id">
                {{ formatCandidateOption(item) }}
              </option>
            </select>
          </label>

          <button
            type="button"
            class="btn-primary compare-submit"
            :disabled="!canCompare || comparing"
            @click="runCompare"
          >
            {{ comparing ? 'Comparing…' : 'Compare Reports' }}
          </button>
        </div>

        <p v-if="leftId && rightId && leftId === rightId" class="inline-warn" role="status">
          Pick two different reports to compare across models or runs.
        </p>
      </section>

      <!-- 1-Click Run Second Model / Parallel 2-Model Drawer -->
      <section v-if="showRunDrawer && !staticDemoMode && leftId" class="runner-card" aria-label="Run model comparison">
        <div class="section-head">
          <h2>{{ runnerMode === 'parallel' ? 'Run 2 Models in Parallel → Auto Consensus Brief' : 'Run Second Model on Same Simulation' }}</h2>
          <div class="runner-head-right">
            <div class="runner-mode-tabs" role="tablist" aria-label="Comparison runner mode">
              <button
                type="button"
                role="tab"
                class="mode-tab-btn"
                :class="{ 'is-active': runnerMode === 'single' }"
                :aria-selected="runnerMode === 'single'"
                :disabled="Boolean(activeRun || parallelRuns)"
                @click="runnerMode = 'single'; runError = ''"
              >
                2nd Model vs. Report A
              </button>
              <button
                type="button"
                role="tab"
                class="mode-tab-btn"
                :class="{ 'is-active': runnerMode === 'parallel' }"
                :aria-selected="runnerMode === 'parallel'"
                :disabled="Boolean(activeRun || parallelRuns)"
                @click="runnerMode = 'parallel'; runError = ''"
              >
                ⚡ Parallel 2-Model Run
              </button>
            </div>
            <span class="meta-chip">Baseline: {{ leftId }}</span>
          </div>
        </div>

        <!-- Single 2nd Model Mode -->
        <template v-if="runnerMode === 'single'">
          <p class="muted-note">
            Generate a fresh report on the exact same simulation and knowledge graph using another configured provider/model,
            streaming live progress via SSE and opening the Cross-Model Diff automatically on completion.
          </p>

          <div class="runner-grid">
            <label class="picker-field">
              <span class="field-label">Provider</span>
              <select v-model="runProvider" aria-label="Comparison Provider" @change="onProviderChange">
                <option v-for="p in providers" :key="p.provider" :value="p.provider">
                  {{ p.label }}{{ p.is_default ? ' (Active Default)' : '' }}
                </option>
              </select>
            </label>

            <label class="picker-field">
              <span class="field-label">Model</span>
              <input
                v-model="runModel"
                type="text"
                list="compare-model-suggestions"
                aria-label="Comparison Model"
                placeholder="Model identifier"
              />
              <datalist id="compare-model-suggestions">
                <option v-for="m in activeSuggestedModels" :key="m" :value="m" />
              </datalist>
            </label>

            <label class="picker-field">
              <span class="field-label">Depth</span>
              <select v-model="runDepth" aria-label="Comparison Depth">
                <option value="fast">Fast (recommended)</option>
                <option value="standard">Standard</option>
              </select>
            </label>

            <label class="picker-field">
              <span class="field-label">Max Requests</span>
              <input v-model.number="runMaxRequests" type="number" min="3" max="60" aria-label="Max Requests" />
            </label>

            <label class="picker-field">
              <span class="field-label">Max Seconds</span>
              <input v-model.number="runMaxSeconds" type="number" min="30" max="900" aria-label="Max Seconds" />
            </label>
          </div>

          <label class="confirm-row">
            <input v-model="runConfirmed" type="checkbox" />
            <span>
              I explicitly authorize up to <strong>{{ runMaxRequests }}</strong> requests /
              <strong>{{ runMaxSeconds }}s</strong> on <strong>{{ activeProviderLabel }}</strong>
              (<code>{{ runModel || 'default' }}</code>).
            </span>
          </label>

          <div class="runner-actions">
            <button
              type="button"
              class="btn-primary"
              :disabled="!canLaunchComparison"
              @click="launchComparisonRun"
            >
              {{ launchingRun ? 'Launching Comparison Run…' : activeRun ? 'Generating Comparison Report…' : 'Launch Comparison Run' }}
            </button>
            <span v-if="runError" class="error-inline" role="alert">{{ runError }}</span>
          </div>

          <div v-if="activeRun" class="run-progress-box" role="status">
            <div class="run-progress-head">
              <span>
                <strong>{{ activeRun.label || activeRun.provider }}</strong> · <code>{{ activeRun.model }}</code>
                (<code>{{ activeRun.report_id }}</code>)
              </span>
              <span class="meta-chip chip-accent">{{ activeRun.progress }}% · {{ activeRun.status }}</span>
            </div>
            <div class="bar-track">
              <div class="bar-fill fill-b" :style="{ width: `${Math.min(100, Math.max(4, activeRun.progress || 4))}%` }"></div>
            </div>
            <p class="muted-note">{{ activeRun.message || 'Streaming live progress…' }}</p>
          </div>
        </template>

        <!-- Parallel 2-Model Mode -->
        <template v-else>
          <p class="muted-note">
            Launch two distinct configured models concurrently on the same simulation and knowledge graph.
            Both reports stream progress side by side, and the Multi-Model Consensus Brief opens automatically when both complete.
          </p>

          <div class="parallel-targets-grid">
            <div class="parallel-target-card target-a">
              <div class="parallel-target-head">
                <span class="side-badge badge-a">Model A</span>
                <span class="field-label">Left Comparison Run</span>
              </div>
              <div class="parallel-target-fields">
                <label class="picker-field">
                  <span class="field-label">Provider A</span>
                  <select v-model="parallelProviderA" aria-label="Parallel Provider A" @change="onParallelProviderAChange">
                    <option v-for="p in providers" :key="`pa-${p.provider}`" :value="p.provider">
                      {{ p.label }}{{ p.is_default ? ' (Active Default)' : '' }}
                    </option>
                  </select>
                </label>
                <label class="picker-field">
                  <span class="field-label">Model A</span>
                  <input
                    v-model="parallelModelA"
                    type="text"
                    list="parallel-model-a-suggestions"
                    aria-label="Parallel Model A"
                    placeholder="Model A identifier"
                  />
                  <datalist id="parallel-model-a-suggestions">
                    <option v-for="m in parallelSuggestedModelsA" :key="`ma-${m}`" :value="m" />
                  </datalist>
                </label>
              </div>
            </div>

            <div class="parallel-target-card target-b">
              <div class="parallel-target-head">
                <span class="side-badge badge-b">Model B</span>
                <span class="field-label">Right Comparison Run</span>
              </div>
              <div class="parallel-target-fields">
                <label class="picker-field">
                  <span class="field-label">Provider B</span>
                  <select v-model="parallelProviderB" aria-label="Parallel Provider B" @change="onParallelProviderBChange">
                    <option v-for="p in providers" :key="`pb-${p.provider}`" :value="p.provider">
                      {{ p.label }}{{ p.is_default ? ' (Active Default)' : '' }}
                    </option>
                  </select>
                </label>
                <label class="picker-field">
                  <span class="field-label">Model B</span>
                  <input
                    v-model="parallelModelB"
                    type="text"
                    list="parallel-model-b-suggestions"
                    aria-label="Parallel Model B"
                    placeholder="Model B identifier"
                  />
                  <datalist id="parallel-model-b-suggestions">
                    <option v-for="m in parallelSuggestedModelsB" :key="`mb-${m}`" :value="m" />
                  </datalist>
                </label>
              </div>
            </div>
          </div>

          <div class="parallel-budget-grid">
            <label class="picker-field">
              <span class="field-label">Depth</span>
              <select v-model="parallelDepth" aria-label="Parallel Depth">
                <option value="fast">Fast (recommended)</option>
                <option value="standard">Standard</option>
              </select>
            </label>

            <label class="picker-field">
              <span class="field-label">Total Max Requests (~{{ parallelPerRunRequests }}/model)</span>
              <input v-model.number="parallelMaxRequests" type="number" min="6" max="120" aria-label="Parallel Max Requests" />
            </label>

            <label class="picker-field">
              <span class="field-label">Max Seconds (per model)</span>
              <input v-model.number="parallelMaxSeconds" type="number" min="30" max="900" aria-label="Parallel Max Seconds" />
            </label>
          </div>

          <p v-if="parallelTargetConflict" class="inline-warn" role="status">
            Pick two distinct provider/model pairs to run a true cross-model comparison.
          </p>

          <label class="confirm-row">
            <input v-model="parallelConfirmed" type="checkbox" aria-label="Authorize parallel two-model run" />
            <span>
              I explicitly authorize running two models in parallel (up to <strong>{{ parallelMaxRequests }}</strong> total requests /
              <strong>{{ parallelMaxSeconds }}s</strong>) on <strong>{{ parallelProviderALabel }}</strong> (<code>{{ parallelModelA || 'default' }}</code>)
              and <strong>{{ parallelProviderBLabel }}</strong> (<code>{{ parallelModelB || 'default' }}</code>).
            </span>
          </label>

          <div class="runner-actions">
            <button
              type="button"
              class="btn-primary"
              :disabled="!canLaunchParallel"
              @click="launchParallelRun"
            >
              {{ launchingParallel ? 'Launching Parallel Batch…' : parallelRuns ? 'Generating Both Reports…' : '⚡ Launch Both Models in Parallel' }}
            </button>
            <span v-if="runError" class="error-inline" role="alert">{{ runError }}</span>
          </div>

          <div v-if="parallelRuns" class="parallel-progress-grid" role="status">
            <div v-for="sideKey in ['left', 'right']" :key="sideKey" class="run-progress-box">
              <template v-if="parallelRuns[sideKey]">
                <div class="run-progress-head">
                  <span>
                    <span class="side-badge" :class="sideKey === 'left' ? 'badge-a' : 'badge-b'">
                      {{ sideKey === 'left' ? 'Model A' : 'Model B' }}
                    </span>
                    <strong>{{ parallelRuns[sideKey].label || parallelRuns[sideKey].provider }}</strong> ·
                    <code>{{ parallelRuns[sideKey].model }}</code>
                  </span>
                  <span class="meta-chip chip-accent">
                    {{ parallelRuns[sideKey].progress }}% · {{ parallelRuns[sideKey].status }}
                  </span>
                </div>
                <div class="bar-track">
                  <div
                    class="bar-fill"
                    :class="sideKey === 'left' ? 'fill-a' : 'fill-b'"
                    :style="{ width: `${Math.min(100, Math.max(4, parallelRuns[sideKey].progress || 4))}%` }"
                  ></div>
                </div>
                <p class="muted-note">{{ parallelRuns[sideKey].message || 'Streaming live progress…' }}</p>
              </template>
            </div>
          </div>
        </template>
      </section>

      <!-- States -->
      <div v-if="loadingCandidates" class="state-box">Loading completed reports…</div>
      <div v-else-if="loadError" class="state-box error" role="alert">{{ loadError }}</div>
      <div v-else-if="candidates.length < 2" class="state-box">
        At least two completed reports are needed for Cross-Model Diff.
        <template v-if="!staticDemoMode && providers.length > 0 && leftId">
          Use <strong>+ Run Second Model</strong> above to generate a second-model comparison report right here.
        </template>
        <template v-else>
          Generate a second report (for example, using another model or provider) and return here.
        </template>
      </div>
      <div v-else-if="compareError" class="state-box error" role="alert">{{ compareError }}</div>

      <!-- Diff Results -->
      <template v-if="diff">
        <!-- Consensus & Model Overview -->
        <section class="summary-card" aria-label="Consensus overview">
          <div class="summary-top">
            <div class="consensus-gauge" :class="`band-${diff.consensus.band}`">
              <span class="gauge-score">{{ diff.consensus.score }}</span>
              <span class="gauge-caption">/ 100 Consensus</span>
              <span class="gauge-band">{{ formatBand(diff.consensus.band) }}</span>
            </div>

            <div class="scope-pills">
              <span class="meta-chip" :class="{ 'chip-accent': diff.scope_match.same_simulation }">
                {{ diff.scope_match.same_simulation ? 'Same Simulation' : 'Cross-Simulation' }}
              </span>
              <span class="meta-chip" :class="{ 'chip-accent': isVerifiedCrossModel }">
                {{ modelComparisonLabel }}
              </span>
              <span class="meta-chip">
                {{ diff.consensus.signals_used }} Signals Compared
              </span>
            </div>
          </div>

          <div class="side-cards">
            <article class="run-card run-left">
              <div class="run-card-head">
                <span class="side-badge badge-a">Report A</span>
                <button
                  type="button"
                  class="text-link"
                  @click="router.push({ name: 'Report', params: { reportId: diff.left.report_id } })"
                >
                  Open Report ↗
                </button>
              </div>
              <h2 class="run-title">{{ diff.left.title }}</h2>
              <div class="run-model-row">
                <span class="model-pill">{{ formatModelBadge(diff.left) }}</span>
                <span class="meta-chip">{{ diff.left.report_mode }}</span>
                <span class="meta-chip">{{ diff.left.report_depth }}</span>
              </div>
              <dl class="run-stats">
                <div>
                  <dt>Quality</dt>
                  <dd>{{ formatNullable(diff.left.quality_score, '/100') }}</dd>
                </div>
                <div>
                  <dt>Runtime</dt>
                  <dd>{{ formatRuntime(diff.left.elapsed_seconds) }}</dd>
                </div>
                <div>
                  <dt>Sections</dt>
                  <dd>{{ diff.left.section_count }}</dd>
                </div>
                <div>
                  <dt>Words</dt>
                  <dd>{{ diff.left.word_count.toLocaleString() }}</dd>
                </div>
                <div>
                  <dt>Issues</dt>
                  <dd>{{ diff.left.validation_issue_count }}</dd>
                </div>
              </dl>
            </article>

            <article class="run-card run-right">
              <div class="run-card-head">
                <span class="side-badge badge-b">Report B</span>
                <button
                  type="button"
                  class="text-link"
                  @click="router.push({ name: 'Report', params: { reportId: diff.right.report_id } })"
                >
                  Open Report ↗
                </button>
              </div>
              <h2 class="run-title">{{ diff.right.title }}</h2>
              <div class="run-model-row">
                <span class="model-pill">{{ formatModelBadge(diff.right) }}</span>
                <span class="meta-chip">{{ diff.right.report_mode }}</span>
                <span class="meta-chip">{{ diff.right.report_depth }}</span>
              </div>
              <dl class="run-stats">
                <div>
                  <dt>Quality</dt>
                  <dd>{{ formatNullable(diff.right.quality_score, '/100') }}</dd>
                </div>
                <div>
                  <dt>Runtime</dt>
                  <dd>{{ formatRuntime(diff.right.elapsed_seconds) }}</dd>
                </div>
                <div>
                  <dt>Sections</dt>
                  <dd>{{ diff.right.section_count }}</dd>
                </div>
                <div>
                  <dt>Words</dt>
                  <dd>{{ diff.right.word_count.toLocaleString() }}</dd>
                </div>
                <div>
                  <dt>Issues</dt>
                  <dd>{{ diff.right.validation_issue_count }}</dd>
                </div>
              </dl>
            </article>
          </div>
        </section>

        <!-- Multi-Model Consensus Brief -->
        <section v-if="diff.consensus_brief" class="panel-card consensus-brief-card" aria-label="Multi-model consensus brief">
          <div class="section-head">
            <div>
              <h2>{{ diff.consensus_brief.comparison_kind === 'same_model_rerun' ? 'Same-Model Rerun Brief' : 'Multi-Model Consensus Brief' }}</h2>
              <p class="brief-band-sub">{{ diff.consensus_brief.band_label }}</p>
            </div>
            <div class="brief-export-actions">
              <a
                v-if="!staticDemoMode"
                class="btn-outline brief-export-btn"
                :href="briefMarkdownUrl"
                download
              >
                Export Brief (.md)
              </a>
              <button
                v-else
                type="button"
                class="btn-outline brief-export-btn"
                @click="downloadDemoBrief('md')"
              >
                Export Brief (.md)
              </button>
              <a
                v-if="!staticDemoMode"
                class="btn-primary brief-export-btn"
                :href="briefHtmlUrl"
                download
              >
                Export Executive Brief (.html)
              </a>
              <button
                v-else
                type="button"
                class="btn-primary brief-export-btn"
                @click="downloadDemoBrief('html')"
              >
                Export Executive Brief (.html)
              </button>
              <a
                v-if="!staticDemoMode"
                class="btn-outline brief-export-btn brief-slides-btn"
                :href="briefSlidesUrl"
                download
              >
                Export Slides (.html / PDF)
              </a>
              <button
                v-else
                type="button"
                class="btn-outline brief-export-btn brief-slides-btn"
                @click="downloadDemoBrief('slides')"
              >
                Export Slides (.html / PDF)
              </button>
            </div>
          </div>

          <p class="brief-verdict">{{ diff.consensus_brief.executive_verdict }}</p>

          <div v-if="diff.consensus_brief.scope_caveats?.length" class="brief-caveats" role="note">
            <p v-for="(caveat, idx) in diff.consensus_brief.scope_caveats" :key="`cav-${idx}`">
              <strong>Scope caveat:</strong> {{ caveat }}
            </p>
          </div>

          <div class="brief-columns">
            <div class="brief-col brief-col-agree">
              <h3>High-Confidence Agreements ({{ diff.consensus_brief.agreements?.length || 0 }})</h3>
              <ul v-if="diff.consensus_brief.agreements?.length" class="brief-list">
                <li v-for="(item, idx) in diff.consensus_brief.agreements" :key="`a-${idx}`">
                  <strong>{{ item.title }}</strong>
                  <span>{{ item.detail }}</span>
                </li>
              </ul>
              <p v-else class="brief-empty">No overlapping high-confidence signals recorded.</p>
            </div>

            <div class="brief-col brief-col-diverge">
              <h3>Key Divergences &amp; Fault Lines ({{ diff.consensus_brief.divergences?.length || 0 }})</h3>
              <ul v-if="diff.consensus_brief.divergences?.length" class="brief-list">
                <li v-for="(item, idx) in diff.consensus_brief.divergences" :key="`d-${idx}`">
                  <strong>{{ item.title }}</strong>
                  <span>{{ item.detail }}</span>
                </li>
              </ul>
              <p v-else class="brief-empty">No major forecast, stance, or grounding divergences flagged.</p>
            </div>
          </div>

          <div v-if="diff.consensus_brief.recommended_checks?.length" class="brief-checks">
            <h3>Recommended Next Source Checks</h3>
            <ol>
              <li v-for="(check, idx) in diff.consensus_brief.recommended_checks" :key="`c-${idx}`">
                {{ check }}
              </li>
            </ol>
          </div>

          <p class="brief-honesty">{{ diff.consensus_brief.honesty_notice }}</p>
        </section>

        <!-- Model-Sensitivity Alerts -->
        <section v-if="diff.alerts?.length" class="alerts-stack" aria-label="Model sensitivity alerts">
          <div
            v-for="alert in diff.alerts"
            :key="alert.code"
            class="alert-banner"
            :class="`alert-${alert.severity}`"
            role="status"
          >
            <strong>{{ alert.title }}</strong>
            <span>{{ alert.detail }}</span>
          </div>
        </section>

        <!-- Forecast Probability Deltas -->
        <section class="panel-card" aria-label="Forecast probability comparison">
          <div class="section-head">
            <h2>Forecast Outcome Deltas</h2>
            <div v-if="diff.forecast_comparison.available" class="head-badges">
              <span
                class="meta-chip"
                :class="diff.forecast_comparison.modal_agreement ? 'chip-ok' : 'chip-warn'"
              >
                {{ diff.forecast_comparison.modal_agreement ? 'Modal Outcome Agrees' : 'Modal Outcome Flipped' }}
              </span>
              <span class="meta-chip">
                Max Δ {{ diff.forecast_comparison.max_abs_delta_pp.toFixed(1) }} pp
              </span>
            </div>
            <span v-else class="meta-chip">Evidence-Only / No Probabilities</span>
          </div>

          <div v-if="!diff.forecast_comparison.available" class="muted-note">
            At least one report ran in qualitative / evidence-only mode without synthesized probabilities, so numeric probability deltas are omitted.
          </div>

          <div v-else class="outcome-list">
            <div
              v-for="row in diff.forecast_comparison.outcomes"
              :key="row.key"
              class="outcome-row"
            >
              <div class="outcome-header">
                <span class="outcome-label">{{ row.label }}</span>
                <span class="delta-badge" :class="deltaClass(row.delta_pp)">
                  {{ formatSignedPp(row.delta_pp) }}
                </span>
              </div>
              <div class="bar-pair">
                <div class="bar-line">
                  <span class="bar-tag">A</span>
                  <div class="bar-track">
                    <div class="bar-fill fill-a" :style="{ width: `${Math.min(100, row.left_probability)}%` }"></div>
                  </div>
                  <span class="bar-val">{{ row.left_probability.toFixed(1) }}%</span>
                </div>
                <div class="bar-line">
                  <span class="bar-tag">B</span>
                  <div class="bar-track">
                    <div class="bar-fill fill-b" :style="{ width: `${Math.min(100, row.right_probability)}%` }"></div>
                  </div>
                  <span class="bar-val">{{ row.right_probability.toFixed(1) }}%</span>
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- Stakeholder Stance Comparison -->
        <section class="panel-card" aria-label="Stakeholder stance comparison">
          <div class="section-head">
            <h2>Stakeholder Stance Shifts</h2>
            <div class="head-badges">
              <span class="meta-chip">{{ diff.stance_comparison.evaluated_count }} Evaluated</span>
              <span
                class="meta-chip"
                :class="diff.stance_comparison.flipped_count > 0 ? 'chip-warn' : 'chip-ok'"
              >
                {{ diff.stance_comparison.flipped_count }} Shifted
              </span>
            </div>
          </div>

          <p v-if="!diff.stance_comparison.stakeholders.length" class="muted-note">
            No named simulation stakeholder profiles were matched in both reports.
          </p>

          <div v-else class="stance-table-wrap">
            <table class="stance-table">
              <thead>
                <tr>
                  <th>Stakeholder</th>
                  <th>Report A Stance</th>
                  <th>Report B Stance</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="row in diff.stance_comparison.stakeholders"
                  :key="row.entity"
                  :class="{ 'row-flipped': row.flipped }"
                >
                  <td>
                    <div class="entity-name">{{ row.entity }}</div>
                    <div v-if="row.left_excerpt || row.right_excerpt" class="entity-excerpts">
                      <span v-if="row.left_excerpt"><strong>A:</strong> {{ row.left_excerpt }}</span>
                      <span v-if="row.right_excerpt"><strong>B:</strong> {{ row.right_excerpt }}</span>
                    </div>
                  </td>
                  <td>
                    <span class="stance-pill" :class="`stance-${row.left_stance}`">{{ row.left_stance }}</span>
                  </td>
                  <td>
                    <span class="stance-pill" :class="`stance-${row.right_stance}`">{{ row.right_stance }}</span>
                  </td>
                  <td>
                    <span class="status-pill" :class="row.flipped ? 'status-shift' : 'status-match'">
                      {{ row.flipped ? 'SHIFTED' : 'ALIGNED' }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <!-- Grounding & Citation Overlap -->
        <section class="panel-card" aria-label="Grounding and citation overlap">
          <div class="section-head">
            <h2>Grounding &amp; Citation Overlap</h2>
            <div class="head-badges">
              <span class="meta-chip chip-accent">
                Jaccard {{ formatPercent(diff.grounding_comparison.citation_jaccard) }}
              </span>
              <span class="meta-chip">
                Shared {{ diff.grounding_comparison.shared_citations.length }}
              </span>
              <span class="meta-chip">
                A: {{ diff.grounding_comparison.left_citation_count }} · B: {{ diff.grounding_comparison.right_citation_count }}
              </span>
            </div>
          </div>

          <div class="cite-columns">
            <div class="cite-col">
              <h3>Shared Citations ({{ diff.grounding_comparison.shared_citations.length }})</h3>
              <div v-if="diff.grounding_comparison.shared_citations.length" class="chip-wrap">
                <span v-for="c in diff.grounding_comparison.shared_citations" :key="c" class="cite-chip chip-shared">
                  {{ c }}
                </span>
              </div>
              <p v-else class="muted-note">No shared citation IDs detected.</p>
            </div>
            <div class="cite-col">
              <h3>Report A Only ({{ diff.grounding_comparison.left_only_citations.length }})</h3>
              <div v-if="diff.grounding_comparison.left_only_citations.length" class="chip-wrap">
                <span v-for="c in diff.grounding_comparison.left_only_citations" :key="c" class="cite-chip">
                  {{ c }}
                </span>
              </div>
              <p v-else class="muted-note">None</p>
            </div>
            <div class="cite-col">
              <h3>Report B Only ({{ diff.grounding_comparison.right_only_citations.length }})</h3>
              <div v-if="diff.grounding_comparison.right_only_citations.length" class="chip-wrap">
                <span v-for="c in diff.grounding_comparison.right_only_citations" :key="c" class="cite-chip chip-b">
                  {{ c }}
                </span>
              </div>
              <p v-else class="muted-note">None</p>
            </div>
          </div>
        </section>

        <!-- Section & Theme Divergence -->
        <section class="panel-card" aria-label="Section and theme divergence">
          <div class="section-head">
            <h2>Outline &amp; Theme Divergence</h2>
            <span class="meta-chip">
              Lexical Overlap {{ formatPercent(diff.section_comparison.lexical_jaccard) }}
            </span>
          </div>

          <div class="theme-block">
            <h3>Shared Key Themes</h3>
            <div class="chip-wrap">
              <span v-for="term in diff.section_comparison.shared_themes" :key="term" class="cite-chip chip-shared">
                {{ term }}
              </span>
            </div>
          </div>

          <div class="outline-columns">
            <div>
              <h3>Report A Sections ({{ diff.section_comparison.left_sections.length }})</h3>
              <ul class="section-list">
                <li v-for="sec in diff.section_comparison.left_sections" :key="`l-${sec}`">{{ sec }}</li>
              </ul>
            </div>
            <div>
              <h3>Report B Sections ({{ diff.section_comparison.right_sections.length }})</h3>
              <ul class="section-list">
                <li v-for="sec in diff.section_comparison.right_sections" :key="`r-${sec}`">{{ sec }}</li>
              </ul>
            </div>
          </div>
        </section>
      </template>
    </main>
  </div>
</template>

<script setup>
import BrandMark from '../components/BrandMark.vue'
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  compareModels,
  getModelConsensusBriefUrl,
  getModelDiffCandidates,
  getModelDiffProviders,
  getReportProgress,
  runModelDiffComparison,
  runParallelModelComparison,
} from '../api/report'
import { subscribeProgressStream } from '../api/stream'
import { isDemoMode } from '../demo/demoConfig'

const route = useRoute()
const router = useRouter()
const staticDemoMode = isDemoMode()

const candidates = ref([])
const loadingCandidates = ref(false)
const loadError = ref('')

const leftId = ref('')
const rightId = ref('')
const comparing = ref(false)
const compareError = ref('')
const diff = ref(null)

// 1-Click Run Second Model & Parallel 2-Model state
const providers = ref([])
const showRunDrawer = ref(false)
const runnerMode = ref('single')
const runProvider = ref('')
const runModel = ref('')
const runDepth = ref('fast')
const runMaxRequests = ref(15)
const runMaxSeconds = ref(240)
const runConfirmed = ref(false)
const runError = ref('')
const launchingRun = ref(false)
const activeRun = ref(null)
let runStreamUnsub = null
let runFallbackTimer = null

const parallelProviderA = ref('')
const parallelModelA = ref('')
const parallelProviderB = ref('')
const parallelModelB = ref('')
const parallelDepth = ref('fast')
const parallelMaxRequests = ref(24)
const parallelMaxSeconds = ref(240)
const parallelConfirmed = ref(false)
const launchingParallel = ref(false)
const parallelRuns = ref(null)
const parallelStreamUnsubs = new Map()
const parallelFallbackTimers = new Map()
let parallelFinalizeTriggered = false
let isUnmounted = false

const activeProviderObj = computed(() => providers.value.find((p) => p.provider === runProvider.value) || null)
const activeProviderLabel = computed(() => activeProviderObj.value?.label || runProvider.value || 'provider')
const activeSuggestedModels = computed(() => activeProviderObj.value?.suggested_models || [])

const parallelProviderAObj = computed(() => providers.value.find((p) => p.provider === parallelProviderA.value) || null)
const parallelProviderBObj = computed(() => providers.value.find((p) => p.provider === parallelProviderB.value) || null)
const parallelProviderALabel = computed(() => parallelProviderAObj.value?.label || parallelProviderA.value || 'Model A')
const parallelProviderBLabel = computed(() => parallelProviderBObj.value?.label || parallelProviderB.value || 'Model B')
const parallelSuggestedModelsA = computed(() => parallelProviderAObj.value?.suggested_models || [])
const parallelSuggestedModelsB = computed(() => parallelProviderBObj.value?.suggested_models || [])
const parallelPerRunRequests = computed(() =>
  Math.max(3, Math.floor(Math.max(6, Math.min(120, Number(parallelMaxRequests.value) || 24)) / 2))
)
const parallelTargetConflict = computed(() => {
  const mA = parallelModelA.value.trim().toLowerCase()
  const mB = parallelModelB.value.trim().toLowerCase()
  return Boolean(parallelProviderA.value && parallelProviderB.value && mA && mB && parallelProviderA.value === parallelProviderB.value && mA === mB)
})
const canLaunchParallel = computed(() =>
  Boolean(
    !launchingParallel.value &&
    !parallelRuns.value &&
    !activeRun.value &&
    leftId.value &&
    parallelProviderA.value &&
    parallelModelA.value.trim() &&
    parallelProviderB.value &&
    parallelModelB.value.trim() &&
    !parallelTargetConflict.value &&
    parallelConfirmed.value
  )
)

const briefMarkdownUrl = computed(() =>
  diff.value ? getModelConsensusBriefUrl(diff.value.left.report_id, diff.value.right.report_id, 'md') : '#'
)
const briefHtmlUrl = computed(() =>
  diff.value ? getModelConsensusBriefUrl(diff.value.left.report_id, diff.value.right.report_id, 'html') : '#'
)
const briefSlidesUrl = computed(() =>
  diff.value ? getModelConsensusBriefUrl(diff.value.left.report_id, diff.value.right.report_id, 'slides') : '#'
)

async function downloadDemoBrief(format) {
  if (!diff.value?.consensus_brief) return
  if (format === 'slides') {
    const { buildDemoConsensusSlideDeckHtml } = await import('../utils/demoSlideDeck')
    const html = buildDemoConsensusSlideDeckHtml(diff.value)
    const blob = new Blob([html], { type: 'text/html;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `consensus-slides-${diff.value.left.report_id}-vs-${diff.value.right.report_id}.html`
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
    return
  }
  const b = diff.value.consensus_brief
  const escHtml = (v) =>
    String(v ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
  let content = ''
  let mime = 'text/markdown;charset=utf-8'
  let ext = 'md'
  if (format === 'html') {
    ext = 'html'
    mime = 'text/html;charset=utf-8'
    const aHtml = (b.agreements || []).map(x => `<li><strong>${escHtml(x.title)}</strong>: ${escHtml(x.detail)}</li>`).join('')
    const dHtml = (b.divergences || []).map(x => `<li><strong>${escHtml(x.title)}</strong>: ${escHtml(x.detail)}</li>`).join('')
    const cHtml = (b.recommended_checks || []).map(x => `<li>${escHtml(x)}</li>`).join('')
    const cavHtml = (b.scope_caveats || []).length
      ? `<h2>Comparison Scope Caveats</h2><ul>${b.scope_caveats.map(x => `<li>${escHtml(x)}</li>`).join('')}</ul>`
      : ''
    content = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>${escHtml(b.title)}</title></head><body style="font-family:system-ui,sans-serif;max-width:860px;margin:28px auto;padding:0 20px;line-height:1.55;"><h1>${escHtml(b.title)}</h1><p><strong>Score: ${b.consensus_score}/100 (${escHtml(b.band_label)})</strong></p><p>${escHtml(b.executive_verdict)}</p>${cavHtml}<h2>High-Confidence Agreements</h2><ul>${aHtml}</ul><h2>Key Divergences</h2><ul>${dHtml}</ul><h2>Recommended Checks</h2><ol>${cHtml}</ol><p style="color:#5E5E62;font-size:12px;">${escHtml(b.honesty_notice)}</p></body></html>`
  } else {
    const caveatLines = (b.scope_caveats || []).length
      ? ['', '## Comparison Scope Caveats', ...b.scope_caveats.map(x => `- ${x}`)]
      : []
    const lines = [
      `# ${b.title}`,
      '',
      `> **Score:** \`${b.consensus_score}/100\` — **${b.band_label}**`,
      `> ${b.executive_verdict}`,
      ...caveatLines,
      '',
      '## High-Confidence Agreements',
      ...(b.agreements || []).map(x => `- **${x.title}:** ${x.detail}`),
      '',
      '## Key Divergences & Fault Lines',
      ...(b.divergences || []).map(x => `- **${x.title}:** ${x.detail}`),
      '',
      '## Recommended Next Source Checks',
      ...(b.recommended_checks || []).map((x, i) => `${i + 1}. ${x}`),
      '',
      `_${b.honesty_notice}_`,
    ]
    content = lines.join('\n')
  }
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `consensus-brief-${diff.value.left.report_id}-vs-${diff.value.right.report_id}.${ext}`
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
const canLaunchComparison = computed(
  () =>
    Boolean(
      !launchingRun.value &&
      !activeRun.value &&
      !parallelRuns.value &&
      leftId.value &&
      runProvider.value &&
      runModel.value.trim() &&
      runConfirmed.value
    )
)

const onProviderChange = () => {
  if (activeProviderObj.value?.default_model) {
    runModel.value = activeProviderObj.value.default_model
  }
}

const onParallelProviderAChange = () => {
  if (parallelProviderAObj.value?.default_model) {
    parallelModelA.value = parallelProviderAObj.value.default_model
  }
}

const onParallelProviderBChange = () => {
  if (parallelProviderBObj.value?.default_model) {
    parallelModelB.value = parallelProviderBObj.value.default_model
  }
}

const stopRunTracking = () => {
  if (runStreamUnsub) {
    const unsub = runStreamUnsub
    runStreamUnsub = null
    unsub()
  }
  if (runFallbackTimer) {
    clearInterval(runFallbackTimer)
    runFallbackTimer = null
  }
}

const stopParallelSideTracking = (side) => {
  const unsub = parallelStreamUnsubs.get(side)
  if (unsub) {
    parallelStreamUnsubs.delete(side)
    unsub()
  }
  const timer = parallelFallbackTimers.get(side)
  if (timer) {
    parallelFallbackTimers.delete(side)
    clearInterval(timer)
  }
}

const stopParallelTracking = () => {
  for (const side of ['left', 'right']) {
    stopParallelSideTracking(side)
  }
}

const refreshCandidates = async () => {
  const res = await getModelDiffCandidates({ limit: 100 })
  if (res?.success && res.data) {
    candidates.value = res.data.reports || []
  }
}

const handleRunSnapshot = async (snap, { deferTerminal = false } = {}) => {
  if (isUnmounted || !activeRun.value || !snap) return
  const status = String(snap.effective_status || snap.status || activeRun.value.status || 'generating').toLowerCase()
  const progress = Number.isFinite(Number(snap.progress)) ? Number(snap.progress) : activeRun.value.progress
  activeRun.value = {
    ...activeRun.value,
    status,
    progress,
    message: snap.message || activeRun.value.message,
  }
  if (deferTerminal) return
  if (status === 'completed' || status === 'needs_review') {
    const finishedReportId = activeRun.value.report_id
    stopRunTracking()
    activeRun.value = null
    showRunDrawer.value = false
    runConfirmed.value = false
    await refreshCandidates()
    rightId.value = finishedReportId
    if (canCompare.value) {
      await runCompare()
    }
  } else if (status === 'failed' || status === 'interrupted' || status === 'cancelled' || status === 'stopped') {
    stopRunTracking()
    runError.value = snap.message || snap.reason || `Comparison run ended with status: ${status}`
    activeRun.value = null
  }
}

const startRunFallbackPoll = (reportId) => {
  if (isUnmounted || runFallbackTimer) return () => {}
  const tick = async () => {
    try {
      const res = await getReportProgress(reportId)
      if (res?.success && res.data) {
        await handleRunSnapshot(res.data)
      }
    } catch {
      // ignore transient poll errors while task initializes
    }
  }
  tick()
  runFallbackTimer = setInterval(tick, 2000)
  return () => {
    if (runFallbackTimer) {
      clearInterval(runFallbackTimer)
      runFallbackTimer = null
    }
  }
}

const launchComparisonRun = async () => {
  if (!canLaunchComparison.value) return
  launchingRun.value = true
  stopRunTracking()
  runError.value = ''
  try {
    const res = await runModelDiffComparison({
      source_report_id: leftId.value,
      provider: runProvider.value,
      model: runModel.value.trim(),
      report_depth: runDepth.value,
      confirmed: true,
      max_requests: Math.max(3, Math.min(60, Number(runMaxRequests.value) || 15)),
      max_seconds: Math.max(30, Math.min(900, Number(runMaxSeconds.value) || 240)),
    })
    if (!res?.success || !res.data?.report_id) {
      runError.value = res?.error || 'Could not start comparison report.'
      return
    }
    const launched = res.data
    activeRun.value = {
      report_id: launched.report_id,
      provider: launched.provider,
      label: launched.label || launched.provider,
      model: launched.model,
      status: launched.status || 'pending',
      progress: 5,
      message: `Queued ${launched.label || launched.provider} (${launched.model})…`,
    }
    runStreamUnsub = subscribeProgressStream(`/api/stream/report/${encodeURIComponent(launched.report_id)}`, {
      onProgress: (snap) => handleRunSnapshot(snap, { deferTerminal: true }),
      onDone: (info) => {
        runStreamUnsub = null
        if (isUnmounted) return
        if (info?.reason === 'timeout') {
          startRunFallbackPoll(launched.report_id)
        } else if (info?.data) {
          handleRunSnapshot(info.data)
        } else if (activeRun.value) {
          handleRunSnapshot(activeRun.value)
        }
      },
      fallbackPoll: () => startRunFallbackPoll(launched.report_id),
    })
  } catch (err) {
    runError.value = err?.response?.data?.error || err?.message || 'Failed to launch comparison run.'
  } finally {
    launchingRun.value = false
  }
}

const TERMINAL_SUCCESS_STATUSES = new Set(['completed', 'needs_review'])
const TERMINAL_FAILURE_STATUSES = new Set(['failed', 'interrupted', 'cancelled', 'stopped'])

const handleParallelSnapshot = async (side, snap, { deferTerminal = false } = {}) => {
  if (isUnmounted || !parallelRuns.value?.[side] || !snap) return
  const current = parallelRuns.value[side]
  const status = String(snap.effective_status || snap.status || current.status || 'generating').toLowerCase()
  const progress = Number.isFinite(Number(snap.progress)) ? Number(snap.progress) : current.progress
  const isSuccess = TERMINAL_SUCCESS_STATUSES.has(status)
  const isFailure = TERMINAL_FAILURE_STATUSES.has(status)
  parallelRuns.value = {
    ...parallelRuns.value,
    [side]: {
      ...current,
      status,
      progress: isSuccess ? 100 : progress,
      message: isSuccess ? 'Report ready — waiting for peer model…' : (snap.message || current.message),
    },
  }
  if (deferTerminal) return

  if (isSuccess || isFailure) {
    stopParallelSideTracking(side)
  }
  if (isFailure) {
    const sideLabel = side === 'left' ? 'Model A' : 'Model B'
    const detail = snap.message || snap.reason || `status: ${status}`
    runError.value = runError.value
      ? `${runError.value} | ${sideLabel}: ${detail}`
      : `${sideLabel} ended with ${detail}`
  }

  const leftRun = parallelRuns.value?.left
  const rightRun = parallelRuns.value?.right
  if (!leftRun || !rightRun) return
  const leftDone = TERMINAL_SUCCESS_STATUSES.has(leftRun.status) || TERMINAL_FAILURE_STATUSES.has(leftRun.status)
  const rightDone = TERMINAL_SUCCESS_STATUSES.has(rightRun.status) || TERMINAL_FAILURE_STATUSES.has(rightRun.status)
  if (!leftDone || !rightDone) return

  if (TERMINAL_SUCCESS_STATUSES.has(leftRun.status) && TERMINAL_SUCCESS_STATUSES.has(rightRun.status)) {
    if (parallelFinalizeTriggered) return
    parallelFinalizeTriggered = true
    const finishedLeftId = leftRun.report_id
    const finishedRightId = rightRun.report_id
    stopParallelTracking()
    parallelRuns.value = null
    showRunDrawer.value = false
    parallelConfirmed.value = false
    await refreshCandidates()
    leftId.value = finishedLeftId
    rightId.value = finishedRightId
    if (canCompare.value) {
      await runCompare()
      await nextTick()
      document.querySelector('.consensus-brief-card')?.scrollIntoView?.({ behavior: 'smooth', block: 'start' })
    }
  } else {
    const anySucceeded =
      TERMINAL_SUCCESS_STATUSES.has(leftRun.status) || TERMINAL_SUCCESS_STATUSES.has(rightRun.status)
    stopParallelTracking()
    parallelRuns.value = null
    if (anySucceeded) {
      await refreshCandidates()
    }
  }
}

const startParallelFallbackPoll = (side, reportId) => {
  if (isUnmounted || parallelFallbackTimers.has(side)) return () => {}
  const tick = async () => {
    try {
      const res = await getReportProgress(reportId)
      if (res?.success && res.data) {
        await handleParallelSnapshot(side, res.data)
      }
    } catch {
      // ignore transient poll errors while task initializes
    }
  }
  tick()
  const timer = setInterval(tick, 2000)
  parallelFallbackTimers.set(side, timer)
  return () => stopParallelSideTracking(side)
}

const launchParallelRun = async () => {
  if (!canLaunchParallel.value) return
  launchingParallel.value = true
  stopRunTracking()
  stopParallelTracking()
  parallelFinalizeTriggered = false
  runError.value = ''
  try {
    const res = await runParallelModelComparison({
      source_report_id: leftId.value,
      targets: [
        { provider: parallelProviderA.value, model: parallelModelA.value.trim() },
        { provider: parallelProviderB.value, model: parallelModelB.value.trim() },
      ],
      report_depth: parallelDepth.value,
      confirmed: true,
      max_requests: Math.max(6, Math.min(120, Number(parallelMaxRequests.value) || 24)),
      max_seconds: Math.max(30, Math.min(900, Number(parallelMaxSeconds.value) || 240)),
    })
    const launchedRuns = res?.data?.runs
    if (!res?.success || !Array.isArray(launchedRuns) || launchedRuns.length < 2) {
      runError.value = res?.error || 'Could not start parallel two-model batch.'
      return
    }
    const leftEntry = launchedRuns.find((r) => r.side === 'left') || launchedRuns[0]
    const rightEntry = launchedRuns.find((r) => r.side === 'right') || launchedRuns[1]
    parallelRuns.value = {
      left: {
        report_id: leftEntry.report_id,
        provider: leftEntry.provider,
        label: leftEntry.label || leftEntry.provider,
        model: leftEntry.model,
        status: leftEntry.status || 'pending',
        progress: 5,
        message: `Queued ${leftEntry.label || leftEntry.provider} (${leftEntry.model})…`,
      },
      right: {
        report_id: rightEntry.report_id,
        provider: rightEntry.provider,
        label: rightEntry.label || rightEntry.provider,
        model: rightEntry.model,
        status: rightEntry.status || 'pending',
        progress: 5,
        message: `Queued ${rightEntry.label || rightEntry.provider} (${rightEntry.model})…`,
      },
    }
    for (const [side, entry] of [['left', leftEntry], ['right', rightEntry]]) {
      const unsub = subscribeProgressStream(`/api/stream/report/${encodeURIComponent(entry.report_id)}`, {
        onProgress: (snap) => handleParallelSnapshot(side, snap, { deferTerminal: true }),
        onDone: (info) => {
          parallelStreamUnsubs.delete(side)
          if (isUnmounted) return
          if (info?.reason === 'timeout') {
            startParallelFallbackPoll(side, entry.report_id)
          } else if (info?.data) {
            handleParallelSnapshot(side, info.data)
          } else if (parallelRuns.value?.[side]) {
            handleParallelSnapshot(side, parallelRuns.value[side])
          }
        },
        fallbackPoll: () => startParallelFallbackPoll(side, entry.report_id),
      })
      parallelStreamUnsubs.set(side, unsub)
    }
  } catch (err) {
    runError.value = err?.response?.data?.error || err?.message || 'Failed to launch parallel comparison run.'
  } finally {
    launchingParallel.value = false
  }
}

const canCompare = computed(() => Boolean(leftId.value && rightId.value && leftId.value !== rightId.value))

const hasRecordedModels = computed(() => {
  if (!diff.value) return false
  const lModel = diff.value.left?.llm_model
  const rModel = diff.value.right?.llm_model
  return Boolean(lModel && lModel !== 'unrecorded' && rModel && rModel !== 'unrecorded')
})

const isVerifiedCrossModel = computed(
  () => hasRecordedModels.value && !diff.value?.scope_match?.same_model
)

const modelComparisonLabel = computed(() => {
  if (!hasRecordedModels.value) return 'Run Comparison (Model Unrecorded)'
  return diff.value?.scope_match?.same_model ? 'Same Model Rerun' : 'Cross-Model Comparison'
})

const formatModelBadge = (side) => {
  const provider = side?.llm_provider && side.llm_provider !== 'unrecorded' ? side.llm_provider : ''
  const model = side?.llm_model && side.llm_model !== 'unrecorded' ? side.llm_model : ''
  if (provider && model) return `${provider} · ${model}`
  if (model) return model
  if (provider) return provider
  return 'Model unrecorded'
}

const truncateLabel = (text, maxLen = 38) => {
  const clean = String(text || '').trim()
  if (clean.length <= maxLen) return clean
  const slice = clean.slice(0, maxLen)
  const lastSpace = slice.lastIndexOf(' ')
  return `${(lastSpace >= 16 ? slice.slice(0, lastSpace) : slice).trimEnd()}…`
}

const formatCandidateOption = (item) => {
  const title = truncateLabel(item.title || item.report_id || '', 38)
  const badge = formatModelBadge(item)
  const parts = []
  if (badge !== 'Model unrecorded') parts.push(badge)
  if (item.quality_score != null) parts.push(`Q${item.quality_score}`)
  const suffix = parts.length ? ` [${parts.join(' · ')}]` : ''
  return `${title}${suffix} (${item.report_id})`
}

const formatBand = (band) => {
  if (band === 'high') return 'High Consensus'
  if (band === 'moderate') return 'Moderate Divergence'
  return 'High Model Sensitivity'
}

const formatNullable = (val, suffix = '') => (val == null ? '—' : `${val}${suffix}`)
const formatRuntime = (sec) => (sec == null ? '—' : `${Number(sec).toFixed(1)}s`)
const formatPercent = (ratio) => (ratio == null ? '—' : `${Math.round(Number(ratio) * 100)}%`)
const formatSignedPp = (delta) => `${delta > 0 ? '+' : ''}${Number(delta).toFixed(1)} pp`

const deltaClass = (delta) => {
  if (Math.abs(delta) >= 15) return 'delta-high'
  if (delta > 0) return 'delta-up'
  if (delta < 0) return 'delta-down'
  return 'delta-flat'
}

const syncQuery = ({ preserveMode = '' } = {}) => {
  const query = {}
  if (leftId.value) query.left = leftId.value
  if (rightId.value) query.right = rightId.value
  const activeMode = preserveMode || (showRunDrawer.value && runnerMode.value === 'parallel' ? 'parallel' : '')
  if (activeMode) query.mode = activeMode
  router.replace({ name: 'ModelCompare', query }).catch(() => {})
}

const runCompare = async (options = {}) => {
  if (!canCompare.value) return
  comparing.value = true
  compareError.value = ''
  syncQuery(options)
  try {
    const res = await compareModels(leftId.value, rightId.value)
    if (!res?.success || !res.data) {
      compareError.value = res?.error || 'Could not compare the selected reports.'
      diff.value = null
      return
    }
    diff.value = res.data
  } catch (err) {
    compareError.value = err?.response?.data?.error || err?.message || 'Comparison request failed.'
    diff.value = null
  } finally {
    comparing.value = false
  }
}

const swapReports = () => {
  if (!leftId.value || !rightId.value) return
  const prevLeft = leftId.value
  leftId.value = rightId.value
  rightId.value = prevLeft
  if (diff.value) {
    runCompare()
  }
}

const pickDefaultPair = (list, queryLeft, queryRight) => {
  const ids = new Set(list.map((c) => c.report_id))
  const chosenLeft = queryLeft && ids.has(queryLeft) ? queryLeft : ''
  const chosenRight = queryRight && ids.has(queryRight) && queryRight !== chosenLeft ? queryRight : ''

  if (chosenLeft && chosenRight) return [chosenLeft, chosenRight]
  if (chosenLeft) {
    const leftObj = list.find((c) => c.report_id === chosenLeft)
    const sameSimPeer = list.find(
      (c) => c.report_id !== chosenLeft && leftObj && c.simulation_id === leftObj.simulation_id
    )
    return [chosenLeft, sameSimPeer?.report_id || '']
  }

  // Prefer the newest pair from the same simulation (ideal for cross-model diff)
  const bySim = new Map()
  for (const item of list) {
    if (!item.simulation_id) continue
    const arr = bySim.get(item.simulation_id) || []
    arr.push(item)
    bySim.set(item.simulation_id, arr)
    if (arr.length >= 2) {
      return [arr[0].report_id, arr[1].report_id]
    }
  }
  if (list.length >= 2) {
    return [list[0].report_id, list[1].report_id]
  }
  return [list[0]?.report_id || '', '']
}

onMounted(async () => {
  loadingCandidates.value = true
  loadError.value = ''
  const initialMode = typeof route.query.mode === 'string' ? route.query.mode : ''
  const initialRunFlag = typeof route.query.run === 'string' ? route.query.run : ''
  const initialLeftQuery = typeof route.query.left === 'string' ? route.query.left : ''
  const initialRightQuery = typeof route.query.right === 'string' ? route.query.right : ''
  try {
    const res = await getModelDiffCandidates({ limit: 100 })
    if (!res?.success || !res.data) {
      loadError.value = res?.error || 'Failed to load completed reports.'
      return
    }
    candidates.value = res.data.reports || []
    const [initLeft, initRight] = pickDefaultPair(
      candidates.value,
      initialLeftQuery,
      initialRightQuery
    )
    leftId.value = initLeft
    rightId.value = initRight
    if (canCompare.value) {
      await runCompare({ preserveMode: initialMode === 'parallel' ? 'parallel' : '' })
    }
    if (!staticDemoMode && typeof getModelDiffProviders === 'function') {
      try {
        const provRes = await getModelDiffProviders()
        if (provRes?.success && provRes.data?.providers?.length) {
          providers.value = provRes.data.providers
          const leftObj = candidates.value.find((c) => c.report_id === leftId.value)
          const alternate = providers.value.find(
            (p) => leftObj && p.provider !== leftObj.llm_provider
          )
          const chosen = alternate || providers.value[0]
          runProvider.value = chosen.provider
          runModel.value = chosen.default_model

          // Pre-populate Parallel 2-Model targets with two distinct providers/models when available
          const firstProv = providers.value[0]
          const secondProv = providers.value[1] || providers.value[0]
          parallelProviderA.value = firstProv.provider
          parallelModelA.value = firstProv.default_model
          parallelProviderB.value = secondProv.provider
          if (secondProv.provider !== firstProv.provider) {
            parallelModelB.value = secondProv.default_model
          } else {
            const altModel = (secondProv.suggested_models || []).find(
              (m) => m && m.toLowerCase() !== String(firstProv.default_model || '').toLowerCase()
            )
            parallelModelB.value = altModel || secondProv.default_model
          }

          if (initialMode === 'parallel' && leftId.value) {
            runnerMode.value = 'parallel'
            showRunDrawer.value = true
          } else if (initialRunFlag === '1' || (leftId.value && !rightId.value)) {
            showRunDrawer.value = true
          }
        }
      } catch {
        // Optional runner metadata; comparison still works without it
      }
    }
  } catch (err) {
    loadError.value = err?.response?.data?.error || err?.message || 'Failed to load completed reports.'
  } finally {
    loadingCandidates.value = false
  }
})

onUnmounted(() => {
  isUnmounted = true
  stopRunTracking()
  stopParallelTracking()
})
</script>

<style scoped>
.model-compare {
  min-height: 100vh;
  background: #FAFAFA;
  color: #171717;
  font-family: 'Space Grotesk', 'Inter', system-ui, sans-serif;
}

.compare-header {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 28px;
  background: #FFFFFF;
  border-bottom: 1px solid #E5E7EB;
}

.header-left,
.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-btn {
  border: none;
  background: transparent;
  font-weight: 800;
  font-size: 1rem;
  letter-spacing: -0.02em;
  color: #171717;
  cursor: pointer;
  padding: 0;
}

.divider { color: #9CA3AF; }
.page-title { font-weight: 600; font-size: 0.92rem; color: #374151; }

.compare-main {
  max-width: 1180px;
  margin: 0 auto;
  padding: 24px 20px 64px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.picker-card,
.summary-card,
.panel-card {
  background: #FFFFFF;
  border: 1px solid #E5E7EB;
  border-radius: 10px;
  padding: 20px;
}

.picker-grid {
  display: grid;
  grid-template-columns: 1fr auto 1fr auto;
  gap: 12px;
  align-items: end;
}

.picker-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.field-label {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  color: #6B7280;
}

.picker-field select {
  width: 100%;
  max-width: 100%;
  min-width: 0;
  padding: 9px 12px;
  border: 1px solid #D1D5DB;
  border-radius: 6px;
  background: #FFFFFF;
  color: #171717;
  font-size: 0.88rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.swap-btn {
  height: 38px;
  width: 38px;
  border: 1px solid #D1D5DB;
  border-radius: 6px;
  background: #F9FAFB;
  cursor: pointer;
  font-size: 1rem;
}

.swap-btn:disabled { opacity: 0.4; cursor: not-allowed; }

.btn-primary {
  height: 38px;
  padding: 0 18px;
  border: none;
  border-radius: 6px;
  background: #171717;
  color: #FFFFFF;
  font-weight: 600;
  font-size: 0.85rem;
  cursor: pointer;
}

.btn-primary:hover:not(:disabled) { background: #FF4500; }
.btn-primary:disabled { opacity: 0.45; cursor: not-allowed; }

.btn-outline {
  padding: 7px 14px;
  border: 1px solid #D1D5DB;
  border-radius: 6px;
  background: #FFFFFF;
  color: #171717;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-outline:hover { border-color: #171717; }

.btn-accent {
  padding: 7px 14px;
  border: 1px solid #FF4500;
  border-radius: 6px;
  background: #FF4500;
  color: #FFFFFF;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}

.btn-accent:hover { background: #E03E00; }

.runner-card {
  background: #FFFFFF;
  border: 1px solid #FED7AA;
  border-radius: 10px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.runner-grid {
  display: grid;
  grid-template-columns: 1.2fr 1.6fr 1fr 0.8fr 0.8fr;
  gap: 12px;
}

.runner-grid input,
.runner-grid select,
.parallel-target-fields input,
.parallel-target-fields select,
.parallel-budget-grid input,
.parallel-budget-grid select {
  width: 100%;
  padding: 8px 10px;
  border: 1px solid #D1D5DB;
  border-radius: 6px;
  background: #FFFFFF;
  color: #171717;
  font-size: 0.86rem;
}

.runner-head-right {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.runner-mode-tabs {
  display: inline-flex;
  padding: 3px;
  border-radius: 8px;
  background: #F3F4F6;
  border: 1px solid #E5E7EB;
  gap: 4px;
}

.mode-tab-btn {
  border: none;
  background: transparent;
  color: #4B5563;
  font-size: 0.78rem;
  font-weight: 600;
  padding: 5px 11px;
  border-radius: 6px;
  cursor: pointer;
}

.mode-tab-btn.is-active {
  background: #FFFFFF;
  color: #171717;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
}

.mode-tab-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.parallel-targets-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.parallel-target-card {
  padding: 14px;
  border-radius: 8px;
  border: 1px solid #E5E7EB;
  background: #FAFAFA;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.parallel-target-card.target-a {
  border-top: 3px solid #171717;
}

.parallel-target-card.target-b {
  border-top: 3px solid #FF4500;
}

.parallel-target-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.parallel-target-fields {
  display: grid;
  grid-template-columns: 1fr 1.25fr;
  gap: 10px;
}

.parallel-budget-grid {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 12px;
}

.parallel-progress-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.brief-slides-btn {
  border-color: rgba(0, 93, 170, 0.35);
  color: #004785;
  background: #F4F9FF;
}

.brief-slides-btn:hover {
  border-color: #005DAA;
  background: #E6F0FF;
}

.confirm-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.84rem;
  color: #374151;
  cursor: pointer;
}

.runner-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.error-inline {
  font-size: 0.82rem;
  color: #B91C1C;
}

.run-progress-box {
  padding: 12px 14px;
  border-radius: 8px;
  background: #FFFBF7;
  border: 1px solid #FED7AA;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.run-progress-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 0.85rem;
}

.inline-warn {
  margin: 10px 0 0;
  font-size: 0.82rem;
  color: #B45309;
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

.summary-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 14px;
  padding-bottom: 16px;
  border-bottom: 1px solid #F3F4F6;
  margin-bottom: 16px;
}

.consensus-gauge {
  display: flex;
  align-items: baseline;
  gap: 10px;
  padding: 10px 16px;
  border-radius: 8px;
  border: 1px solid #E5E7EB;
  background: #F9FAFB;
}

.consensus-gauge.band-high { background: #ECFDF5; border-color: #A7F3D0; color: #065F46; }
.consensus-gauge.band-moderate { background: #FFFBEB; border-color: #FDE68A; color: #92400E; }
.consensus-gauge.band-divergent { background: #FEF2F2; border-color: #FECACA; color: #991B1B; }

.gauge-score {
  font-family: 'JetBrains Mono', monospace;
  font-size: 1.75rem;
  font-weight: 800;
  line-height: 1;
}

.gauge-caption { font-size: 0.8rem; opacity: 0.85; }
.gauge-band {
  margin-left: 6px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
}

.scope-pills,
.head-badges,
.run-model-row,
.chip-wrap {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.meta-chip {
  padding: 3px 8px;
  border-radius: 4px;
  background: #F3F4F6;
  color: #374151;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.7rem;
  font-weight: 600;
}

.chip-accent { background: #FFF5EF; color: #C2410C; }
.chip-ok { background: #ECFDF5; color: #065F46; }
.chip-warn { background: #FEF2F2; color: #B91C1C; }

.side-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.run-card {
  padding: 16px;
  border-radius: 8px;
  border: 1px solid #E5E7EB;
  background: #FAFAFA;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.run-right { border-color: #FED7AA; background: #FFFBF7; }

.run-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.side-badge {
  padding: 3px 10px;
  border-radius: 999px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  font-weight: 700;
}

.badge-a { background: #E5E7EB; color: #171717; }
.badge-b { background: #FFEDD5; color: #C2410C; }

.text-link {
  border: none;
  background: transparent;
  padding: 0;
  color: #171717;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.74rem;
  text-decoration: underline;
  cursor: pointer;
}

.run-title {
  margin: 0;
  font-size: 1rem;
  line-height: 1.35;
}

.model-pill {
  padding: 3px 8px;
  border-radius: 4px;
  background: #171717;
  color: #FFFFFF;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.7rem;
}

.run-stats {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 8px;
  margin: 4px 0 0;
  padding-top: 10px;
  border-top: 1px solid #E5E7EB;
}

.run-stats dt {
  font-size: 0.68rem;
  color: #6B7280;
  text-transform: uppercase;
  font-family: 'JetBrains Mono', monospace;
}

.run-stats dd {
  margin: 2px 0 0;
  font-weight: 700;
  font-size: 0.88rem;
  font-family: 'JetBrains Mono', monospace;
}

.alerts-stack {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.alert-banner {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 12px 16px;
  border-radius: 8px;
  border-left: 4px solid #D1D5DB;
  background: #FFFFFF;
  font-size: 0.86rem;
}

.alert-warning {
  border-left-color: #FF4500;
  background: #FFF7ED;
  color: #7C2D12;
}

.alert-info {
  border-left-color: #4B5563;
  background: #F9FAFB;
  color: #374151;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 14px;
}

.section-head h2 {
  margin: 0;
  font-size: 1.05rem;
}

.muted-note {
  margin: 0;
  font-size: 0.86rem;
  color: #4B5563;
  line-height: 1.5;
}

.outcome-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.outcome-row {
  padding: 12px 14px;
  border: 1px solid #F3F4F6;
  border-radius: 8px;
  background: #FAFAFA;
}

.outcome-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.outcome-label { font-weight: 600; font-size: 0.9rem; }

.delta-badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.74rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 4px;
}

.delta-high { background: #FEF2F2; color: #B91C1C; }
.delta-up { background: #ECFDF5; color: #065F46; }
.delta-down { background: #FFF7ED; color: #C2410C; }
.delta-flat { background: #F3F4F6; color: #4B5563; }

.bar-pair {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.bar-line {
  display: grid;
  grid-template-columns: 20px 1fr 56px;
  align-items: center;
  gap: 8px;
}

.bar-tag,
.bar-val {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.74rem;
  color: #4B5563;
}

.bar-val { text-align: right; font-weight: 700; color: #171717; }

.bar-track {
  height: 10px;
  background: #E5E7EB;
  border-radius: 999px;
  overflow: hidden;
}

.bar-fill { height: 100%; border-radius: 999px; transition: width 0.25s ease; }
.fill-a { background: #171717; }
.fill-b { background: #FF4500; }

.stance-table-wrap {
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

.stance-table {
  width: 100%;
  min-width: 560px;
  border-collapse: collapse;
  font-size: 0.85rem;
}

.stance-table th,
.stance-table td {
  text-align: left;
  padding: 10px 12px;
  border-bottom: 1px solid #F3F4F6;
  vertical-align: top;
}

.stance-table th {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.7rem;
  text-transform: uppercase;
  color: #6B7280;
}

.row-flipped { background: #FFFBF7; }
.entity-name { font-weight: 700; margin-bottom: 4px; }

.entity-excerpts {
  display: flex;
  flex-direction: column;
  gap: 3px;
  font-size: 0.76rem;
  color: #6B7280;
  line-height: 1.4;
}

.stance-pill,
.status-pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: capitalize;
}

.stance-supportive { background: #ECFDF5; color: #065F46; }
.stance-cautious { background: #FFFBEB; color: #92400E; }
.stance-opposed { background: #FEF2F2; color: #B91C1C; }
.stance-neutral { background: #F3F4F6; color: #4B5563; }

.status-shift { background: #FFEDD5; color: #C2410C; text-transform: uppercase; }
.status-match { background: #ECFDF5; color: #065F46; text-transform: uppercase; }

.cite-columns {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

.cite-col h3,
.theme-block h3,
.outline-columns h3 {
  margin: 0 0 8px;
  font-size: 0.8rem;
  font-family: 'JetBrains Mono', monospace;
  text-transform: uppercase;
  color: #4B5563;
}

.cite-chip {
  padding: 3px 8px;
  border-radius: 4px;
  background: #F3F4F6;
  color: #1F2937;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.7rem;
}

.chip-shared { background: #ECFDF5; color: #065F46; }
.chip-b { background: #FFF5EF; color: #C2410C; }

.theme-block { margin-bottom: 16px; }

.outline-columns {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.section-list {
  margin: 0;
  padding-left: 18px;
  font-size: 0.86rem;
  color: #374151;
  line-height: 1.65;
}

/* Multi-Model Consensus Brief */
.consensus-brief-card {
  border-top: 3px solid #0D0E11;
}

.brief-band-sub {
  margin: 3px 0 0;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  color: #5E5E62;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.brief-export-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.brief-export-btn {
  display: inline-flex;
  align-items: center;
  padding: 7px 12px;
  font-size: 0.78rem;
  font-weight: 600;
  text-decoration: none;
  border-radius: 8px;
  cursor: pointer;
}

.brief-verdict {
  margin: 0 0 16px;
  padding: 12px 14px;
  border-radius: 10px;
  background: #FAF8F7;
  border: 1px solid rgba(28, 27, 27, 0.08);
  color: #1C1B1B;
  font-size: 0.9rem;
  line-height: 1.55;
}

.brief-caveats {
  margin: 0 0 14px;
  padding: 10px 14px;
  border-radius: 9px;
  background: #FFFBEB;
  border: 1px solid #FDE68A;
  border-left: 3px solid #B45309;
  color: #78350F;
  font-size: 0.82rem;
  line-height: 1.45;
}

.brief-caveats p {
  margin: 0;
}

.brief-caveats p + p {
  margin-top: 4px;
}

.brief-columns {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 14px;
}

.brief-col {
  padding: 14px 16px;
  border-radius: 10px;
  background: #FFFFFF;
  border: 1px solid rgba(28, 27, 27, 0.10);
}

.brief-col-agree {
  border-left: 3px solid #005DAA;
  background: #FAFCFF;
}

.brief-col-diverge {
  border-left: 3px solid #D83900;
  background: #FFFCFA;
}

.brief-col h3,
.brief-checks h3 {
  margin: 0 0 10px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #374151;
}

.brief-list {
  margin: 0;
  padding-left: 16px;
  display: flex;
  flex-direction: column;
  gap: 9px;
  font-size: 0.84rem;
}

.brief-list li strong {
  display: block;
  color: #1C1B1B;
  margin-bottom: 2px;
}

.brief-list li span {
  color: #5E5E62;
  line-height: 1.45;
}

.brief-empty {
  margin: 0;
  font-size: 0.82rem;
  color: #5E5E62;
}

.brief-checks {
  padding: 12px 14px;
  border-radius: 10px;
  background: #F6F3F2;
  border: 1px solid rgba(28, 27, 27, 0.08);
  margin-bottom: 10px;
}

.brief-checks ol {
  margin: 0;
  padding-left: 18px;
  font-size: 0.82rem;
  color: #1C1B1B;
  line-height: 1.5;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.brief-honesty {
  margin: 0;
  font-size: 0.74rem;
  color: #5E5E62;
  line-height: 1.45;
}

@media (max-width: 820px) {
  .brief-columns { grid-template-columns: 1fr; }
  .compare-header {
    height: auto;
    min-height: 60px;
    flex-wrap: wrap;
    gap: 10px 14px;
    padding: 10px 14px;
  }
  .header-left,
  .header-right {
    flex-wrap: wrap;
  }
  .header-right {
    width: 100%;
    justify-content: flex-start;
  }
  .compare-main {
    padding: 16px 12px 48px;
  }
  .picker-grid,
  .runner-grid,
  .parallel-targets-grid,
  .parallel-target-fields,
  .parallel-budget-grid,
  .parallel-progress-grid { grid-template-columns: 1fr; }
  .side-cards,
  .cite-columns,
  .outline-columns { grid-template-columns: 1fr; }
  .run-stats { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
</style>
