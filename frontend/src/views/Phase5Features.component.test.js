import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createRouter, createMemoryHistory } from 'vue-router'
import Home from './Home.vue'
import ModelCompareView from './ModelCompareView.vue'

const graphMocks = vi.hoisted(() => ({
  listStarterPacks: vi.fn(),
  getStarterPack: vi.fn(),
  discoverWebSources: vi.fn(),
  listScenarioTemplates: vi.fn(),
  getScenarioTemplate: vi.fn(),
  createScenarioTemplate: vi.fn(),
  deleteScenarioTemplate: vi.fn(),
}))

const reportMocks = vi.hoisted(() => ({
  getModelDiffCandidates: vi.fn(),
  compareModels: vi.fn(),
  getModelDiffProviders: vi.fn(),
  runModelDiffComparison: vi.fn(),
  runParallelModelComparison: vi.fn(),
  getReportProgress: vi.fn(),
}))

vi.mock('../api/graph', () => ({
  listStarterPacks: graphMocks.listStarterPacks,
  getStarterPack: graphMocks.getStarterPack,
  discoverWebSources: graphMocks.discoverWebSources,
  listScenarioTemplates: graphMocks.listScenarioTemplates,
  getScenarioTemplate: graphMocks.getScenarioTemplate,
  createScenarioTemplate: graphMocks.createScenarioTemplate,
  deleteScenarioTemplate: graphMocks.deleteScenarioTemplate,
}))

vi.mock('../api/report', () => ({
  getModelDiffCandidates: reportMocks.getModelDiffCandidates,
  compareModels: reportMocks.compareModels,
  getModelDiffProviders: reportMocks.getModelDiffProviders,
  runModelDiffComparison: reportMocks.runModelDiffComparison,
  runParallelModelComparison: reportMocks.runParallelModelComparison,
  getReportProgress: reportMocks.getReportProgress,
  getModelConsensusBriefUrl: (left, right, format = 'md') =>
    `/api/report/compare-models/brief?left=${encodeURIComponent(left)}&right=${encodeURIComponent(right)}&format=${format}`,
}))

vi.mock('../utils/workflowInput', () => ({
  workflowInputFingerprint: vi.fn().mockResolvedValue('fp_phase5_test'),
}))

function createTestRouter(initialPath = '/') {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'Home', component: Home },
      { path: '/cases', name: 'Cases', component: { template: '<div>Cases</div>' } },
      { path: '/compare-models', name: 'ModelCompare', component: ModelCompareView },
      { path: '/simulation/compare', name: 'BranchCompare', component: { template: '<div>Branch</div>' } },
      { path: '/report/:reportId', name: 'Report', component: { template: '<div>Report</div>' } },
      { path: '/process/:projectId', name: 'Process', component: { template: '<div>Process</div>' } },
    ],
  })
  router.push(initialPath)
  return router
}

describe('Phase 5 High-Impact UI Features', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    graphMocks.listScenarioTemplates.mockResolvedValue({ success: true, data: { templates: [], total: 0 } })
    graphMocks.listStarterPacks.mockResolvedValue({
      success: true,
      data: {
        packs: [
          {
            pack_id: 'saas_pricing_shock',
            title: 'SaaS Pricing Shock',
            domain: 'pricing_and_revenue',
            description: 'B2B platform raises seat pricing by 28%.',
            document_count: 1,
          },
          {
            pack_id: 'oss_license_change',
            title: 'Open-Source License Change',
            domain: 'developer_ecosystem',
            description: 'Core infra repo shifts from Apache-2.0 to BSL.',
            document_count: 1,
          },
        ],
      },
    })
    graphMocks.getStarterPack.mockResolvedValue({
      success: true,
      data: {
        pack_id: 'saas_pricing_shock',
        title: 'SaaS Pricing Shock',
        domain: 'pricing_and_revenue',
        requirement: 'Evaluate customer churn and net revenue retention under a 28% seat price hike.',
        documents: [
          {
            filename: 'pricing-memo-2027.md',
            text: 'Finance Leadership supports raising standard seats from $100 to $128 (+28%).',
            size_bytes: 76,
          },
        ],
      },
    })
    graphMocks.discoverWebSources.mockResolvedValue({
      success: true,
      data: {
        query: 'California AI transparency rules',
        sources: [
          {
            url: 'https://example.org/sb-942-overview',
            title: 'California SB 942 Compliance Overview',
            snippet: 'Key watermark and enforcement milestones.',
            domain: 'example.org',
            source_kind: 'article',
            published_at: '2026-11-20',
          },
          {
            url: 'https://en.wikipedia.org/wiki/AI_regulation',
            title: 'AI regulation — Wikipedia',
            snippet: 'Global statutory background on AI governance.',
            domain: 'en.wikipedia.org',
            source_kind: 'wikipedia',
            published_at: '2026-10-01',
          },
        ],
        providers_used: ['articles', 'wikipedia'],
        warnings: [],
      },
    })
  })

  it('loads a 1-click Starter Scenario on Home into files and scenario prompt', async () => {
    const router = createTestRouter('/')
    await router.isReady()
    const wrapper = mount(Home, {
      global: {
        plugins: [router],
        stubs: {
          SystemReadiness: true,
          WorkflowControls: true,
          HistoryDatabase: true,
        },
      },
    })
    await flushPromises()

    const pills = wrapper.findAll('.starter-pill')
    expect(pills.length).toBe(2)
    expect(pills[0].text()).toContain('SaaS Pricing Shock')

    await pills[0].trigger('click')
    await flushPromises()

    expect(graphMocks.getStarterPack).toHaveBeenCalledWith('saas_pricing_shock')
    expect(wrapper.text()).toContain('pricing-memo-2027.md')
    expect(wrapper.find('textarea[aria-label="Simulation prompt"]').element.value).toContain('28% seat price hike')
    expect(wrapper.find('.starter-notice').text()).toContain('Loaded "SaaS Pricing Shock"')
  })

  it('discovers public web sources on Home and appends selected links into source URLs', async () => {
    const router = createTestRouter('/')
    await router.isReady()
    const wrapper = mount(Home, {
      global: {
        plugins: [router],
        stubs: {
          SystemReadiness: true,
          WorkflowControls: true,
          HistoryDatabase: true,
        },
      },
    })
    await flushPromises()

    await wrapper.find('.discover-toggle-btn').trigger('click')
    const queryInput = wrapper.find('.discover-input')
    await queryInput.setValue('California AI transparency rules')
    await wrapper.find('.discover-run-btn').trigger('click')
    await flushPromises()

    expect(graphMocks.discoverWebSources).toHaveBeenCalledWith('California AI transparency rules', 5)
    expect(wrapper.findAll('.discover-item').length).toBe(2)

    await wrapper.find('.discover-add-btn').trigger('click')
    await flushPromises()

    const urlsValue = wrapper.find('#home-source-urls').element.value
    expect(urlsValue).toContain('https://example.org/sb-942-overview')
    expect(urlsValue).toContain('https://en.wikipedia.org/wiki/AI_regulation')
  })

  it('renders Multi-Model Consensus Brief card and export links in ModelCompareView', async () => {
    reportMocks.getModelDiffProviders.mockResolvedValue({ success: true, data: { providers: [], total: 0 } })
    reportMocks.getModelDiffCandidates.mockResolvedValue({
      success: true,
      data: {
        total: 2,
        reports: [
          { report_id: 'rep_a', simulation_id: 'sim_1', title: 'Run A', llm_provider: 'venice', llm_model: 'deepseek' },
          { report_id: 'rep_b', simulation_id: 'sim_1', title: 'Run B', llm_provider: 'minimax', llm_model: 'MiniMax-M3' },
        ],
      },
    })
    reportMocks.compareModels.mockResolvedValue({
      success: true,
      data: {
        left: { report_id: 'rep_a', simulation_id: 'sim_1', title: 'Run A', llm_provider: 'venice', llm_model: 'deepseek', report_mode: 'prediction', report_depth: 'fast', quality_score: 98, elapsed_seconds: 15.2, section_count: 4, word_count: 2400, validation_issue_count: 0 },
        right: { report_id: 'rep_b', simulation_id: 'sim_1', title: 'Run B', llm_provider: 'minimax', llm_model: 'MiniMax-M3', report_mode: 'prediction', report_depth: 'fast', quality_score: 95, elapsed_seconds: 21.8, section_count: 4, word_count: 2600, validation_issue_count: 0 },
        scope_match: { same_simulation: true, same_graph: true, same_provider: false, same_model: false },
        consensus: { score: 78, band: 'high', signals_used: 4 },
        alerts: [],
        forecast_comparison: { available: false, outcomes: [] },
        grounding_comparison: { left_citation_count: 3, right_citation_count: 3, shared_citations: ['doc_1'], left_only_citations: [], right_only_citations: [], citation_jaccard: 0.7 },
        stance_comparison: { evaluated_count: 1, agreed_count: 1, flipped_count: 0, agreement_ratio: 1, stakeholders: [] },
        section_comparison: { left_sections: [], right_sections: [], shared_themes: ['pricing'], lexical_jaccard: 0.6 },
        consensus_brief: {
          title: 'Multi-Model Consensus Brief: Run A',
          consensus_score: 78,
          consensus_band: 'high',
          band_label: 'Strong Cross-Model Consensus',
          models: { left: 'venice · deepseek', right: 'minimax · MiniMax-M3' },
          executive_verdict: 'Consensus score is 78/100 comparing venice · deepseek vs. minimax · MiniMax-M3.',
          agreements: [{ category: 'forecast', title: 'Modal outcome aligned: Base case', detail: 'Both models rank Base case highest.' }],
          divergences: [{ category: 'grounding', title: '1 model-specific citation', detail: 'Verify doc_only_b.' }],
          recommended_checks: ['Verify doc_1 verbatim excerpt in Step 4.'],
          honesty_notice: 'Cross-model agreement is not an independent ground-truth forecast.',
        },
      },
    })

    const router = createTestRouter('/compare-models?left=rep_a&right=rep_b')
    await router.isReady()
    const wrapper = mount(ModelCompareView, {
      global: { plugins: [router] },
    })
    await flushPromises()

    const card = wrapper.find('.consensus-brief-card')
    expect(card.exists()).toBe(true)
    expect(card.text()).toContain('Strong Cross-Model Consensus')
    expect(card.text()).toContain('Modal outcome aligned: Base case')
    expect(card.text()).toContain('1 model-specific citation')
    expect(card.text()).toContain('Verify doc_1 verbatim excerpt in Step 4.')

    const links = card.findAll('a.brief-export-btn')
    expect(links.length).toBe(3)
    expect(links[0].attributes('href')).toContain('/api/report/compare-models/brief?left=rep_a&right=rep_b&format=md')
    expect(links[1].attributes('href')).toContain('/api/report/compare-models/brief?left=rep_a&right=rep_b&format=html')
    expect(links[2].attributes('href')).toContain('/api/report/compare-models/brief?left=rep_a&right=rep_b&format=slides')
  })
})
