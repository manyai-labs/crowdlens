<template>
  <div class="home-container">
    <!-- Top Navigation Bar (Obsidian Swiss Optical Studio Shell) -->
    <header class="navbar">
      <div class="navbar-inner">
        <a href="/" class="nav-brand" @click.prevent="router.push('/')">
          <BrandMark theme="dark" size="md" version="v0.2.0" />
        </a>
        <nav class="nav-links" aria-label="Primary navigation">
          <a
            href="/cases"
            class="nav-link cases-link"
            @click.prevent="router.push('/cases')"
          >
            Cases
          </a>
          <a
            href="/compare-models"
            class="nav-link cases-link"
            @click.prevent="router.push('/compare-models')"
          >
            Model Diff
          </a>
          <a
            href="https://github.com/alinojoumi8/crowdlens"
            target="_blank"
            rel="noopener noreferrer"
            class="nav-link github-link"
          >
            <span>Source on GitHub</span>
            <span class="nav-arrow" aria-hidden="true">↗</span>
          </a>
          <span class="nav-divider" aria-hidden="true"></span>
          <span class="nav-status-pill" :class="{ 'is-demo': demoMode }">
            <span class="nav-status-dot" aria-hidden="true"></span>
            <span>{{ demoMode ? 'Static Demo' : 'Ready' }}</span>
          </span>
        </nav>
      </div>
    </header>

    <main class="main-content">
      <!-- Compact Editorial Hero Band -->
      <section class="hero-section">
        <div class="hero-left">
          <div class="tag-row">
            <span class="orange-tag">
              <span class="tag-dot" aria-hidden="true"></span>
              AI Scenario Simulation
            </span>
            <span class="version-text">Local-first · Auditable evidence</span>
          </div>

          <h1 class="main-title">
            Explore how people respond.<br />
            <span class="gradient-text">Start with your sources.</span>
          </h1>

          <div class="hero-desc">
            <p>
              A dress rehearsal for big decisions — <span class="highlight-bold">CrowdLens</span> turns internal documents or web links into a simulated world of <span class="highlight-orange">graph-grounded AI stakeholders</span>.
            </p>
          </div>
        </div>

        <div class="hero-right">
          <div class="logo-container">
            <div class="hero-emblem-tile" aria-label="CrowdLens optical prism emblem">
              <span class="reticle reticle-tl" aria-hidden="true"></span>
              <span class="reticle reticle-tr" aria-hidden="true"></span>
              <span class="reticle reticle-bl" aria-hidden="true"></span>
              <span class="reticle reticle-br" aria-hidden="true"></span>
              <svg
                class="hero-emblem-svg"
                viewBox="0 0 64 64"
                fill="none"
                role="img"
                aria-label="CrowdLens: intersecting optical lenses framing a vermilion focal prism and three perspective nodes"
              >
                <path
                  d="M 32.00 19.04 C 38.68 21.89 43.99 27.20 46.84 33.88 C 43.99 40.56 38.68 45.87 32.00 48.72 C 25.32 45.87 20.01 40.56 17.16 33.88 C 20.01 27.20 25.32 21.89 32.00 19.04 Z"
                  fill="#FF4500"
                />
                <path
                  d="M 15.38 17.38 C 24.64 15.56 34.19 18.47 40.86 25.14 C 47.53 31.81 50.44 41.36 48.62 50.62 C 39.36 52.44 29.81 49.53 23.14 42.86 C 16.47 36.19 13.56 26.64 15.38 17.38 Z"
                  stroke="#F8F8F6"
                  stroke-width="3.6"
                  stroke-linejoin="round"
                />
                <path
                  d="M 48.62 17.38 C 50.44 26.64 47.53 36.19 40.86 42.86 C 34.19 49.53 24.64 52.44 15.38 50.62 C 13.56 41.36 16.47 31.81 23.14 25.14 C 29.81 18.47 39.36 15.56 48.62 17.38 Z"
                  stroke="#F8F8F6"
                  stroke-width="3.6"
                  stroke-linejoin="round"
                />
                <circle cx="32" cy="9.8" r="3.4" fill="#F8F8F6" />
                <circle cx="9.8" cy="38.2" r="3.4" fill="#F8F8F6" />
                <circle cx="54.2" cy="38.2" r="3.4" fill="#F8F8F6" />
              </svg>
            </div>
          </div>
          <button
            type="button"
            class="scroll-down-btn"
            aria-label="Scroll to simulation setup"
            @click="scrollToBottom"
          >
            ↓
          </button>
        </div>
      </section>

      <!-- Two-Column Swiss Optical Setup Workbench -->
      <section id="scenario-setup" class="dashboard-section">
        <!-- Left Rail (5 cols): Readiness, Capabilities, Workflow Sequence -->
        <div class="left-panel">
          <div class="panel-header">
            <span class="status-dot" aria-hidden="true">■</span>
            <span>System Status</span>
          </div>

          <SystemReadiness />

          <p class="section-desc">
            Upload documents or web links to explore a scenario. Simulated reactions stress-test possibilities; they are not verified forecasts.
          </p>

          <div class="metrics-row">
            <div class="metric-card">
              <div class="metric-icon-box" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                  <rect x="4" y="4" width="16" height="16" rx="2" />
                  <rect x="9" y="9" width="6" height="6" />
                  <path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3" />
                </svg>
              </div>
              <div class="metric-value">Local First</div>
              <div class="metric-label">Runs on your hardware</div>
            </div>
            <div class="metric-card">
              <div class="metric-icon-box metric-icon-accent" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                  <circle cx="12" cy="12" r="3" />
                  <circle cx="5" cy="6" r="2" />
                  <circle cx="19" cy="6" r="2" />
                  <circle cx="5" cy="18" r="2" />
                  <circle cx="19" cy="18" r="2" />
                  <path d="M6.7 7.4L9.8 10.2M17.3 7.4L14.2 10.2M6.7 16.6L9.8 13.8M17.3 16.6L14.2 13.8" />
                </svg>
              </div>
              <div class="metric-value">Any Model</div>
              <div class="metric-label">Local Ollama or hosted APIs</div>
            </div>
          </div>

          <div class="steps-container">
            <div class="steps-header">
              <span class="diamond-icon" aria-hidden="true">◇</span>
              <span>Workflow Sequence</span>
            </div>
            <div class="workflow-list">
              <div
                v-for="(step, i) in steps"
                :key="step.num"
                class="workflow-item"
                :class="{ 'is-active': i === 0 }"
              >
                <span class="step-num">{{ step.num }}</span>
                <div class="step-info">
                  <div class="step-title">{{ step.title }}</div>
                  <div class="step-desc">{{ step.desc }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Right Studio Card (7 cols): Interactive Setup Console -->
        <div class="right-panel">
          <div v-if="demoMode" class="console-box demo-console-box">
            <div class="console-section">
              <div class="console-header">
                <span>INTERACTIVE STATIC DEMO</span>
                <span class="console-meta">0 LLM CALLS · 100% FICTIONAL</span>
              </div>
              <h2 class="demo-title">
                Project Atlas — $49/mo Pro Tier Pricing Change
              </h2>
              <p class="demo-desc">
                Explore CrowdLens&apos;s real 5-step workbench preloaded with 3 fictional source documents, 10 knowledge-graph entities, 6 graph-grounded stakeholder personas, 4 simulated rounds, and both Evidence-Only and 5-Seed Forecast reports.
              </p>
              <div class="demo-doc-list">
                <div v-for="doc in demoDocs" :key="doc" class="file-item">
                  <span class="file-chip-icon" aria-hidden="true">DOC</span>
                  <span class="file-name">{{ doc }}</span>
                </div>
              </div>
              <button
                type="button"
                class="start-scenario start-engine-btn"
                @click="openDemoStep('/process/' + DEMO_IDS.projectId)"
              >
                <span>Launch 5-Step Interactive Demo</span>
                <span aria-hidden="true">→</span>
              </button>
              <div class="demo-quick-links">
                <button type="button" class="source-picker" @click="openDemoEvidenceProposal">
                  Inspect Section 1 Evidence Diff &amp; Sources
                </button>
                <button type="button" class="source-picker" @click="openDemoStep('/report/' + DEMO_IDS.forecastReportId)">
                  View 5-Seed Forecast Mode
                </button>
                <button type="button" class="source-picker" @click="openDemoStep('/case/' + DEMO_IDS.caseId + '/compare')">
                  Compare Case Versions (v1 vs v2)
                </button>
                <button type="button" class="source-picker" @click="openDemoStep('/compare-models')">
                  Try Cross-Model Diff (Venice vs. MiniMax)
                </button>
              </div>
              <p class="demo-footnote">
                Uploading your own documents and running live simulations requires a local install with Ollama or your own API key. All edits in this demo stay in your browser session only.
              </p>
            </div>
          </div>

          <div v-else class="console-box">
            <!-- Quick Start: 1-Click Starter Scenarios & Custom Templates -->
            <div v-if="starterPacks.length > 0 || customTemplates.length > 0" class="console-section starter-scenarios-section">
              <div class="console-header">
                <span class="console-step-label">Quick Start · Starter Scenarios</span>
                <span class="console-meta">1-CLICK SEED · 0 LLM CALLS</span>
              </div>
              <div class="starter-pills" role="group" aria-label="1-click starter scenarios and saved templates">
                <button
                  v-for="pack in starterPacks"
                  :key="pack.pack_id"
                  type="button"
                  class="starter-pill"
                  :class="{ 'is-active': activeStarterId === pack.pack_id }"
                  :disabled="loading || loadingStarterId === pack.pack_id"
                  :title="pack.description"
                  @click="loadStarterScenario(pack.pack_id)"
                >
                  <span class="starter-pill-title">{{ pack.title }}</span>
                  <span class="starter-pill-domain">{{ formatStarterDomain(pack.domain) }}</span>
                </button>
                <div
                  v-for="tmpl in customTemplates"
                  :key="tmpl.template_id"
                  class="starter-pill-custom-wrap"
                  :class="{ 'is-active': activeStarterId === tmpl.template_id }"
                >
                  <button
                    type="button"
                    class="starter-pill starter-pill-custom"
                    :disabled="loading || loadingStarterId === tmpl.template_id"
                    :title="tmpl.description || tmpl.title"
                    @click="loadCustomTemplate(tmpl.template_id)"
                  >
                    <span class="starter-pill-title">{{ tmpl.title }}</span>
                    <span class="starter-pill-domain starter-pill-domain-custom">Custom</span>
                  </button>
                  <button
                    type="button"
                    class="starter-pill-delete"
                    :aria-label="`Delete saved template ${tmpl.title}`"
                    title="Delete saved template"
                    :disabled="loading || deletingTemplateId === tmpl.template_id"
                    @click="removeCustomTemplate(tmpl.template_id)"
                  >
                    ×
                  </button>
                </div>
              </div>
              <p v-if="starterNotice" class="starter-notice" role="status">{{ starterNotice }}</p>
            </div>
            <div v-if="starterPacks.length > 0 || customTemplates.length > 0" class="console-divider"></div>

            <!-- 01 / Sources -->
            <div class="console-section">
              <div class="console-header">
                <span class="console-step-label">01 / Sources</span>
                <span class="console-meta">PDF, MD, MARKDOWN, TXT</span>
              </div>

              <div
                class="upload-zone"
                :class="{ 'is-drag-over': isDragOver, 'has-files': files.length > 0 }"
                @dragover.prevent="handleDragOver"
                @dragleave.prevent="handleDragLeave"
                @drop.prevent="handleDrop"
                @click="triggerFileInput"
              >
                <input
                  ref="fileInput"
                  type="file"
                  multiple
                  accept=".pdf,.md,.markdown,.txt"
                  style="display: none"
                  :disabled="loading"
                  @change="handleFileSelect"
                />
                <div v-if="files.length === 0" class="upload-placeholder">
                  <div class="upload-icon" aria-hidden="true">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
                      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                      <polyline points="17 8 12 3 7 8" />
                      <line x1="12" y1="3" x2="12" y2="15" />
                    </svg>
                  </div>
                  <div class="upload-title">Drag and drop source documents here</div>
                  <div class="upload-hint">or click to browse local files</div>
                </div>
                <div v-else class="file-list">
                  <div v-for="(file, index) in files" :key="index" class="file-item">
                    <span class="file-chip-icon" aria-hidden="true">{{ fileExtBadge(file.name) }}</span>
                    <span class="file-name">{{ file.name }}</span>
                    <button
                      type="button"
                      class="remove-btn"
                      :aria-label="`Remove ${file.name}`"
                      @click.stop="removeFile(index)"
                      @keydown.stop
                    >
                      ×
                    </button>
                  </div>
                </div>
              </div>

              <div class="source-picker-row">
                <button
                  type="button"
                  class="source-picker"
                  aria-label="Choose source files"
                  :disabled="loading"
                  @click="triggerFileInput"
                >
                  Choose source files
                </button>
              </div>

              <div class="url-input-group">
                <div class="url-header-row">
                  <label class="url-label" for="home-source-urls">
                    or paste website link(s) — one per line
                  </label>
                  <button
                    type="button"
                    class="discover-toggle-btn"
                    :aria-expanded="showDiscovery"
                    :disabled="loading"
                    @click="showDiscovery = !showDiscovery"
                  >
                    {{ showDiscovery ? 'Hide Web Discovery' : '✦ Auto-Discover Web Sources' }}
                  </button>
                </div>
                <textarea
                  id="home-source-urls"
                  v-model="urlText"
                  class="url-input"
                  aria-label="Website links"
                  placeholder="https://example.com/article"
                  rows="2"
                  :disabled="loading"
                ></textarea>
              </div>

              <!-- Auto-Discovery Web Research Seeding Panel -->
              <div v-if="showDiscovery" class="web-discovery-panel" aria-label="Web research source discovery">
                <div class="discover-search-row">
                  <input
                    v-model="discoveryQuery"
                    type="text"
                    class="discover-input"
                    aria-label="Topic or policy question to discover web sources"
                    placeholder="Enter a topic (e.g., California AI transparency rules, SaaS seat pricing)..."
                    :disabled="discovering || loading"
                    @keydown.enter.prevent="runWebDiscovery"
                  />
                  <button
                    type="button"
                    class="discover-run-btn"
                    :disabled="discovering || loading || effectiveDiscoveryQuery.length < 3"
                    @click="runWebDiscovery"
                  >
                    {{ discovering ? 'Searching…' : 'Find Sources' }}
                  </button>
                </div>
                <p v-if="discoveryError" class="discover-error" role="alert">{{ discoveryError }}</p>
                <div v-if="discoveredSources.length > 0" class="discover-results">
                  <div class="discover-results-head">
                    <span class="discover-results-meta">
                      {{ discoveredSources.length }} public article(s) found · review &amp; select to add
                    </span>
                    <button
                      type="button"
                      class="discover-add-btn"
                      :disabled="selectedDiscoveryUrls.length === 0"
                      @click="addSelectedDiscoveredUrls"
                    >
                      Add Selected ({{ selectedDiscoveryUrls.length }})
                    </button>
                  </div>
                  <label
                    v-for="item in discoveredSources"
                    :key="item.url"
                    class="discover-item"
                  >
                    <input
                      v-model="selectedDiscoveryUrls"
                      type="checkbox"
                      :value="item.url"
                    />
                    <div class="discover-item-body">
                      <div class="discover-item-top">
                        <span class="discover-kind-pill">{{ item.source_kind }}</span>
                        <span class="discover-domain">{{ item.domain }}</span>
                        <span v-if="item.published_at" class="discover-date">{{ item.published_at }}</span>
                        <a
                          :href="item.url"
                          target="_blank"
                          rel="noopener noreferrer"
                          class="discover-ext-link"
                          @click.stop
                        >
                          Open ↗
                        </a>
                      </div>
                      <div class="discover-item-title">{{ item.title }}</div>
                      <p v-if="item.snippet" class="discover-item-snippet">{{ item.snippet }}</p>
                    </div>
                  </label>
                </div>
              </div>
            </div>

            <div class="console-divider"></div>

            <!-- 02 / Describe scenario -->
            <div class="console-section">
              <div class="console-header">
                <span class="console-step-label">02 / Describe scenario</span>
                <div class="console-header-actions">
                  <button
                    type="button"
                    class="save-template-toggle-btn"
                    :aria-expanded="showSaveTemplate"
                    :disabled="loading || !canSaveTemplate"
                    :title="canSaveTemplate ? 'Save these sources and prompt as a reusable template' : 'Add a source and scenario prompt first'"
                    @click="toggleSaveTemplate"
                  >
                    {{ showSaveTemplate ? 'Close Template Form' : '+ Save as Template' }}
                  </button>
                  <span class="console-meta">Prompt &amp; framing</span>
                </div>
              </div>
              <div v-if="showSaveTemplate" class="save-template-bar" aria-label="Save scenario template">
                <input
                  v-model="templateTitle"
                  type="text"
                  class="save-template-input"
                  aria-label="Template title"
                  placeholder="Template title (e.g., Q3 Pricing Stress Test)..."
                  maxlength="80"
                  :disabled="savingTemplate || loading"
                  @keydown.enter.prevent="saveCurrentAsTemplate"
                />
                <button
                  type="button"
                  class="save-template-confirm-btn"
                  :disabled="savingTemplate || loading || templateTitle.trim().length < 2"
                  @click="saveCurrentAsTemplate"
                >
                  {{ savingTemplate ? 'Saving…' : 'Save Template' }}
                </button>
                <button
                  type="button"
                  class="save-template-cancel-btn"
                  :disabled="savingTemplate"
                  @click="showSaveTemplate = false; saveTemplateError = ''"
                >
                  Cancel
                </button>
                <p v-if="saveTemplateError" class="save-template-error" role="alert">{{ saveTemplateError }}</p>
              </div>
              <div class="input-wrapper">
                <textarea
                  v-model="formData.simulationRequirement"
                  class="code-input"
                  aria-label="Simulation prompt"
                  placeholder="Describe the decision, policy change, or product launch you want stakeholders to stress-test..."
                  rows="5"
                  :disabled="loading"
                ></textarea>
                <div class="model-badge">
                  <span class="model-badge-dot" aria-hidden="true"></span>
                  <span>Local or hosted AI · Graph memory</span>
                </div>
              </div>
            </div>

            <div class="console-divider"></div>

            <!-- 03 / Authorize and start -->
            <div class="console-section btn-section">
              <div class="console-header console-header-tight">
                <h2 class="setup-heading">03 / Authorize and start</h2>
                <span class="console-meta">Guardrails</span>
              </div>
              <WorkflowControls
                authorize
                :input-description="authorizationInput"
                :input-fingerprint="inputFingerprint"
                :estimate-context="estimateContext"
                @authorized="workflowId = $event"
              />
              <p v-if="error" class="setup-error" role="alert">{{ error }}</p>
              <p id="start-help" class="setup-help" role="status">{{ startHelp }}</p>
              <button
                type="button"
                class="start-scenario start-engine-btn"
                aria-describedby="start-help"
                :disabled="!canSubmit || loading"
                @click="startSimulation"
              >
                <span v-if="!loading">Explore Scenario</span>
                <span v-else>Initializing...</span>
                <span class="cta-arrow" aria-hidden="true">→</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      <HistoryDatabase />
    </main>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import BrandMark from '../components/BrandMark.vue'
import WorkflowControls from '../components/WorkflowControls.vue'
import SystemReadiness from '../components/SystemReadiness.vue'
import HistoryDatabase from '../components/HistoryDatabase.vue'
import { workflowInputFingerprint } from '../utils/workflowInput'
import { DEMO_IDS, isDemoMode } from '../demo/demoConfig'
import {
  createScenarioTemplate,
  deleteScenarioTemplate,
  discoverWebSources,
  getScenarioTemplate,
  getStarterPack,
  listScenarioTemplates,
  listStarterPacks,
} from '../api/graph'

const demoMode = isDemoMode(import.meta.env)
const demoDocs = [
  'atlas-pricing-memo-v2.md (fictional)',
  'customer-advisory-notes.txt (fictional)',
  'community-forum-digest.md (fictional)',
]

const steps = [
  { num: '01', title: 'Connect your sources', desc: 'Organize people, topics, and relationships from your documents or links.' },
  { num: '02', title: 'Set up participants', desc: 'Create graph-grounded stakeholder personas and scenario settings.' },
  { num: '03', title: 'Explore reactions', desc: 'Watch multi-round conversations and responses unfold live.' },
  { num: '04', title: 'Review the report & Model Diff', desc: 'Audit grounded evidence, consensus, and cross-model shifts.' },
  { num: '05', title: 'Ask follow-up questions', desc: 'Interrogate simulated participants or the report assistant.' },
]

const router = useRouter()

const formData = ref({ simulationRequirement: '' })
const files = ref([])
const urlText = ref('')
const loading = ref(false)
const workflowId = ref(null)
const inputFingerprint = ref('')
let inputGeneration = 0

const truncateAtWordBoundary = (text, maxLength = 500) => {
  if (!text || text.length <= maxLength) return text
  const cut = text.slice(0, maxLength - 1)
  const lastSpace = cut.lastIndexOf(' ')
  const clean = (lastSpace > Math.floor(maxLength * 0.6) ? cut.slice(0, lastSpace) : cut).replace(/[.,;:!?\s]+$/, '')
  return `${clean}…`
}

const fileExtBadge = (filename) => {
  const name = String(filename || '')
  const idx = name.lastIndexOf('.')
  return idx >= 0 ? name.slice(idx + 1).toUpperCase().slice(0, 4) : 'FILE'
}

const parsedUrls = computed(() =>
  urlText.value.split(/[\s,]+/).map(u => u.trim()).filter(Boolean)
)

const authorizationInput = computed(() =>
  formData.value.simulationRequirement.trim() && (files.value.length || parsedUrls.value.length)
    ? truncateAtWordBoundary(
      `${[...files.value.map(f => `${f.name} (${f.size} bytes)`), ...parsedUrls.value].join(', ')}; ${formData.value.simulationRequirement.trim()}`,
      500
    )
    : ''
)

const error = ref('')
const isDragOver = ref(false)
const fileInput = ref(null)

// Feature 1: 1-Click Starter Scenarios & Custom Templates state
const starterPacks = ref([])
const customTemplates = ref([])
const activeStarterId = ref('')
const loadingStarterId = ref('')
const deletingTemplateId = ref('')
const starterNotice = ref('')
const showSaveTemplate = ref(false)
const templateTitle = ref('')
const savingTemplate = ref(false)
const saveTemplateError = ref('')

// Feature 2: Auto-Discovery Web Research Seeding state
const showDiscovery = ref(false)
const discoveryQuery = ref('')
const discovering = ref(false)
const discoveryError = ref('')
const discoveredSources = ref([])
const selectedDiscoveryUrls = ref([])

const canSaveTemplate = computed(
  () =>
    formData.value.simulationRequirement.trim().length >= 5 &&
    (files.value.length > 0 || parsedUrls.value.length > 0)
)

const effectiveDiscoveryQuery = computed(() => {
  const direct = discoveryQuery.value.trim()
  if (direct) return direct
  return formData.value.simulationRequirement.trim().slice(0, 140)
})

const formatStarterDomain = (domain) =>
  String(domain || '')
    .replace(/_/g, ' ')
    .replace(/\b\w/g, ch => ch.toUpperCase())

onMounted(async () => {
  if (demoMode) return
  try {
    if (typeof listStarterPacks === 'function') {
      const res = await listStarterPacks()
      const packs = res?.data?.packs
      if (Array.isArray(packs)) {
        starterPacks.value = packs
      }
    }
  } catch {
    // Non-blocking: starter packs stay hidden if unavailable.
  }
  try {
    if (typeof listScenarioTemplates === 'function') {
      const res = await listScenarioTemplates()
      const templates = res?.data?.templates
      if (Array.isArray(templates)) {
        customTemplates.value = templates
      }
    }
  } catch {
    // Non-blocking: custom templates stay hidden if unavailable.
  }
})

const toggleSaveTemplate = () => {
  showSaveTemplate.value = !showSaveTemplate.value
  saveTemplateError.value = ''
  if (showSaveTemplate.value && !templateTitle.value.trim()) {
    const firstLine = formData.value.simulationRequirement.trim().split('\n')[0] || ''
    templateTitle.value = firstLine.slice(0, 48).trim()
  }
}

const readFileAsText = async (file) => {
  if (typeof file?.text === 'function') return await file.text()
  return await new Response(file).text()
}

const saveCurrentAsTemplate = async () => {
  if (savingTemplate.value || !canSaveTemplate.value) return
  const title = templateTitle.value.trim()
  if (title.length < 2) {
    saveTemplateError.value = 'Enter a template title (at least 2 characters).'
    return
  }
  savingTemplate.value = true
  saveTemplateError.value = ''
  try {
    const documents = []
    let skippedPdfCount = 0
    for (const f of files.value) {
      const lower = String(f?.name || '').toLowerCase()
      if (lower.endsWith('.md') || lower.endsWith('.markdown') || lower.endsWith('.txt')) {
        const text = await readFileAsText(f)
        if (text.trim()) {
          documents.push({ filename: f.name, text })
        }
      } else {
        skippedPdfCount += 1
      }
    }
    if (documents.length === 0 && parsedUrls.value.length === 0) {
      saveTemplateError.value =
        'Templates save text/markdown files and public URLs. Add a .md/.txt file or web link to save.'
      return
    }
    const res = await createScenarioTemplate({
      title,
      requirement: formData.value.simulationRequirement.trim(),
      urls: parsedUrls.value,
      documents,
    })
    const saved = res?.data
    if (!res?.success || !saved?.template_id) {
      saveTemplateError.value = res?.error || 'Could not save scenario template.'
      return
    }
    customTemplates.value = [
      saved,
      ...customTemplates.value.filter(t => t.template_id !== saved.template_id),
    ]
    activeStarterId.value = saved.template_id
    showSaveTemplate.value = false
    templateTitle.value = ''
    const pdfNote =
      skippedPdfCount > 0
        ? ` (${skippedPdfCount} binary PDF file${skippedPdfCount === 1 ? '' : 's'} not stored in template)`
        : ''
    starterNotice.value = `Saved template "${saved.title}" (${saved.document_count || 0} doc(s), ${saved.url_count || 0} link(s))${pdfNote}.`
  } catch (exc) {
    saveTemplateError.value =
      exc?.response?.data?.error || exc?.message || 'Could not save scenario template.'
  } finally {
    savingTemplate.value = false
  }
}

const loadCustomTemplate = async (templateId) => {
  if (loading.value || loadingStarterId.value) return
  loadingStarterId.value = templateId
  starterNotice.value = ''
  error.value = ''
  try {
    const res = await getScenarioTemplate(templateId)
    const tmpl = res?.data
    if (!tmpl || !tmpl.template_id) {
      throw new Error('Saved template could not be loaded.')
    }
    const seededFiles = (Array.isArray(tmpl.documents) ? tmpl.documents : []).map(doc =>
      new File([String(doc.text || '')], String(doc.filename || 'source.md'), {
        type: 'text/markdown',
      })
    )
    const urls = Array.isArray(tmpl.urls) ? tmpl.urls : []
    files.value = seededFiles
    urlText.value = urls.join('\n')
    formData.value.simulationRequirement = String(tmpl.requirement || '')
    activeStarterId.value = tmpl.template_id
    starterNotice.value = `Loaded template "${tmpl.title}" (${seededFiles.length} doc${seededFiles.length === 1 ? '' : 's'}, ${urls.length} link${urls.length === 1 ? '' : 's'}). Review or edit below, then authorize to launch.`
  } catch (exc) {
    error.value = exc?.response?.data?.error || exc?.message || 'Could not load saved template.'
  } finally {
    loadingStarterId.value = ''
  }
}

const removeCustomTemplate = async (templateId) => {
  if (loading.value || deletingTemplateId.value) return
  deletingTemplateId.value = templateId
  error.value = ''
  try {
    const res = await deleteScenarioTemplate(templateId)
    if (!res?.success) {
      throw new Error(res?.error || 'Could not delete template.')
    }
    customTemplates.value = customTemplates.value.filter(t => t.template_id !== templateId)
    if (activeStarterId.value === templateId) activeStarterId.value = ''
    starterNotice.value = 'Removed saved scenario template.'
  } catch (exc) {
    error.value = exc?.response?.data?.error || exc?.message || 'Could not delete saved template.'
  } finally {
    deletingTemplateId.value = ''
  }
}

const loadStarterScenario = async (packId) => {
  if (loading.value || loadingStarterId.value) return
  loadingStarterId.value = packId
  starterNotice.value = ''
  error.value = ''
  try {
    const res = await getStarterPack(packId)
    const seed = res?.data
    if (!seed || !Array.isArray(seed.documents) || seed.documents.length === 0) {
      throw new Error('Starter scenario returned no documents.')
    }
    const seededFiles = seed.documents.map(doc =>
      new File([String(doc.text || '')], String(doc.filename || `${packId}.md`), {
        type: 'text/markdown',
      })
    )
    files.value = seededFiles
    urlText.value = ''
    formData.value.simulationRequirement = String(seed.requirement || '')
    activeStarterId.value = seed.pack_id
    starterNotice.value = `Loaded "${seed.title}" (${seededFiles.length} source doc${seededFiles.length === 1 ? '' : 's'}). Review or edit below, then authorize to launch.`
  } catch (exc) {
    error.value = exc?.message || 'Could not load starter scenario.'
  } finally {
    loadingStarterId.value = ''
  }
}

const runWebDiscovery = async () => {
  const q = effectiveDiscoveryQuery.value
  if (q.length < 3 || discovering.value) return
  if (!discoveryQuery.value.trim()) discoveryQuery.value = q
  discovering.value = true
  discoveryError.value = ''
  try {
    const res = await discoverWebSources(q, 5)
    const items = Array.isArray(res?.data?.sources) ? res.data.sources : []
    discoveredSources.value = items
    if (items.length === 0) {
      discoveryError.value = 'No public articles matched that topic. Try a broader query or paste URLs directly.'
      selectedDiscoveryUrls.value = []
      return
    }
    const existing = new Set(parsedUrls.value)
    selectedDiscoveryUrls.value = items
      .filter(s => !existing.has(s.url))
      .slice(0, 3)
      .map(s => s.url)
  } catch (exc) {
    discoveryError.value = exc?.message || 'Web source discovery failed. Paste URLs manually instead.'
    discoveredSources.value = []
    selectedDiscoveryUrls.value = []
  } finally {
    discovering.value = false
  }
}

const addSelectedDiscoveredUrls = () => {
  if (!selectedDiscoveryUrls.value.length) return
  const merged = Array.from(new Set([...parsedUrls.value, ...selectedDiscoveryUrls.value]))
  urlText.value = merged.join('\n')
  selectedDiscoveryUrls.value = []
  showDiscovery.value = false
}

const estimateContext = computed(() => ({
  file_bytes: files.value.reduce((total, f) => total + (f.size || 0), 0),
  file_count: files.value.length,
  url_count: parsedUrls.value.length,
}))

watch([files, () => formData.value.simulationRequirement, parsedUrls], async () => {
  const token = ++inputGeneration
  workflowId.value = null
  inputFingerprint.value = ''
  try {
    const value = await workflowInputFingerprint(files.value, formData.value.simulationRequirement, parsedUrls.value)
    if (token === inputGeneration) {
      inputFingerprint.value = value
      if (error.value.startsWith('Could not fingerprint')) error.value = ''
    }
  } catch (exc) {
    if (token === inputGeneration) error.value = 'Could not fingerprint this input: ' + exc.message
  }
}, { deep: true })

const canSubmit = computed(() => {
  return !!workflowId.value && formData.value.simulationRequirement.trim() !== '' &&
    (files.value.length > 0 || parsedUrls.value.length > 0)
})

const startHelp = computed(() => {
  if (loading.value) return 'Preparing your scenario…'
  if (!files.value.length && !parsedUrls.value.length) return 'Add a document or website link in step 1 to continue.'
  if (!formData.value.simulationRequirement.trim()) return 'Describe the scenario in step 2 to continue.'
  if (!workflowId.value) return 'Authorize this workflow in step 3 before starting.'
  return 'Your sources and scenario are authorized. Ready to start.'
})

const triggerFileInput = () => { if (!loading.value) fileInput.value?.click() }
const handleFileSelect = (event) => { addFiles(Array.from(event.target.files)) }
const handleDragOver = () => { isDragOver.value = true }
const handleDragLeave = () => { isDragOver.value = false }
const handleDrop = (e) => { isDragOver.value = false; addFiles(Array.from(e.dataTransfer.files)) }

const addFiles = (newFiles) => {
  const allowed = ['.pdf', '.md', '.markdown', '.txt']
  const valid = newFiles.filter(f => allowed.some(ext => f.name.toLowerCase().endsWith(ext)))
  if (valid.length < newFiles.length) {
    error.value = 'Some files were skipped. Supported formats: PDF, MD, MARKDOWN, TXT.'
  } else {
    error.value = ''
  }
  files.value = [...files.value, ...valid]
}

const removeFile = (index) => { files.value.splice(index, 1) }

const openDemoStep = (path) => {
  window.scrollTo(0, 0)
  router.push(path)
}

const openDemoEvidenceProposal = () => {
  window.scrollTo(0, 0)
  router.push({
    name: 'Report',
    params: { reportId: DEMO_IDS.evidenceReportId },
    query: { section: '1', proposal: DEMO_IDS.proposalId },
  })
}

const scrollToBottom = () => {
  document.getElementById('scenario-setup')?.scrollIntoView({ behavior: 'smooth' })
}

const startSimulation = () => {
  if (!canSubmit.value || loading.value) return
  import('../store/pendingUpload.js').then(({ setPendingUpload }) => {
    setPendingUpload(files.value, formData.value.simulationRequirement, parsedUrls.value, null, workflowId.value)
    router.push({ name: 'Process', params: { projectId: 'new' } })
  })
}
</script>
