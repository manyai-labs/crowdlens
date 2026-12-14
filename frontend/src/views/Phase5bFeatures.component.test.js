import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createRouter, createMemoryHistory } from 'vue-router'
import Home from './Home.vue'
import ModelCompareView from './ModelCompareView.vue'
import Step4Report from '../components/Step4Report.vue'

const graphMocks = vi.hoisted(() => ({
  listStarterPacks: vi.fn(),
  getStarterPack: vi.fn(),
  discoverWebSources: vi.fn(),
  listScenarioTemplates: vi.fn(),
  getScenarioTemplate: vi.fn(),
  createScenarioTemplate: vi.fn(),
  deleteScenarioTemplate: vi.fn(),
  benchmarkGraphEmbeddings: vi.fn(),
  getGraphQuality: vi.fn(),
  reembedGraph: vi.fn(),
}))

const reportMocks = vi.hoisted(() => ({
  getModelDiffCandidates: vi.fn(),
  compareModels: vi.fn(),
  getModelDiffProviders: vi.fn(),
  runModelDiffComparison: vi.fn(),
  runParallelModelComparison: vi.fn(),
  getReportProgress: vi.fn(),
  getReport: vi.fn(),
  getAgentLog: vi.fn(),
  getConsoleLog: vi.fn(),
  generateReport: vi.fn(),
  resumeReport: vi.fn(),
  regenerateReportSection: vi.fn(),
  getReportRevisions: vi.fn(),
}))

vi.mock('../api/graph', () => ({
  listStarterPacks: graphMocks.listStarterPacks,
  getStarterPack: graphMocks.getStarterPack,
  discoverWebSources: graphMocks.discoverWebSources,
  listScenarioTemplates: graphMocks.listScenarioTemplates,
  getScenarioTemplate: graphMocks.getScenarioTemplate,
  createScenarioTemplate: graphMocks.createScenarioTemplate,
  deleteScenarioTemplate: graphMocks.deleteScenarioTemplate,
  benchmarkGraphEmbeddings: graphMocks.benchmarkGraphEmbeddings,
  getGraphQuality: graphMocks.getGraphQuality,
  reembedGraph: graphMocks.reembedGraph,
}))

vi.mock('../api/report', () => ({
  getModelDiffCandidates: reportMocks.getModelDiffCandidates,
  compareModels: reportMocks.compareModels,
  getModelDiffProviders: reportMocks.getModelDiffProviders,
  runModelDiffComparison: reportMocks.runModelDiffComparison,
  runParallelModelComparison: reportMocks.runParallelModelComparison,
  getReportProgress: reportMocks.getReportProgress,
  getReport: reportMocks.getReport,
  getAgentLog: reportMocks.getAgentLog,
  getConsoleLog: reportMocks.getConsoleLog,
  generateReport: reportMocks.generateReport,
  resumeReport: reportMocks.resumeReport,
  regenerateReportSection: reportMocks.regenerateReportSection,
  getReportRevisions: reportMocks.getReportRevisions,
  getModelConsensusBriefUrl: (left, right, format = 'md') =>
    `/api/report/compare-models/brief?left=${encodeURIComponent(left)}&right=${encodeURIComponent(right)}&format=${format}`,
}))

vi.mock('../utils/workflowInput', () => ({
  workflowInputFingerprint: vi.fn().mockResolvedValue('fp_phase5b_test'),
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

describe('Phase 5B — Parallel 2-Model Runs, Slide Decks & Saved Templates', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    graphMocks.listStarterPacks.mockResolvedValue({ success: true, data: { packs: [] } })
    graphMocks.listScenarioTemplates.mockResolvedValue({ success: true, data: { templates: [], total: 0 } })
    graphMocks.getGraphQuality.mockResolvedValue({ success: false })
    reportMocks.getAgentLog.mockResolvedValue({ success: true, data: { logs: [], from_line: 0 } })
    reportMocks.getConsoleLog.mockResolvedValue({ success: true, data: { logs: [], from_line: 0 } })
    reportMocks.getReportRevisions.mockResolvedValue({ success: true, data: [] })
  })

  it('saves, reloads, and deletes a Custom Scenario Template on Home', async () => {
    graphMocks.createScenarioTemplate.mockResolvedValue({
      success: true,
      data: {
        template_id: 'tmpl_abcdef012345',
        title: 'Q3 Pricing Playbook',
        description: 'Custom scenario',
        document_count: 1,
        url_count: 1,
      },
    })
    graphMocks.getScenarioTemplate.mockResolvedValue({
      success: true,
      data: {
        template_id: 'tmpl_abcdef012345',
        title: 'Q3 Pricing Playbook',
        requirement: 'Test enterprise churn under +20% renewal pricing.',
        urls: ['https://example.org/pricing-benchmark'],
        documents: [{ filename: 'memo.md', text: 'Enterprise renewals rise 20% in Q3.' }],
      },
    })
    graphMocks.deleteScenarioTemplate.mockResolvedValue({
      success: true,
      data: { template_id: 'tmpl_abcdef012345', deleted: true },
    })

    const router = createTestRouter('/')
    await router.isReady()
    const wrapper = mount(Home, {
      global: {
        plugins: [router],
        stubs: { SystemReadiness: true, WorkflowControls: true, HistoryDatabase: true },
      },
    })
    await flushPromises()

    // Populate source doc, URL, and prompt
    const mdFile = new File(['Enterprise renewals rise 20% in Q3.'], 'memo.md', { type: 'text/markdown' })
    wrapper.vm.addFiles([mdFile])
    await wrapper.find('#home-source-urls').setValue('https://example.org/pricing-benchmark')
    await wrapper.find('textarea[aria-label="Simulation prompt"]').setValue(
      'Test enterprise churn under +20% renewal pricing.'
    )
    await flushPromises()

    // Open Save Template form and save
    const saveToggle = wrapper.find('.save-template-toggle-btn')
    expect(saveToggle.attributes('disabled')).toBeUndefined()
    await saveToggle.trigger('click')
    await wrapper.find('.save-template-input').setValue('Q3 Pricing Playbook')
    await wrapper.find('.save-template-confirm-btn').trigger('click')
    await flushPromises()

    expect(graphMocks.createScenarioTemplate).toHaveBeenCalledWith(expect.objectContaining({
      title: 'Q3 Pricing Playbook',
      requirement: 'Test enterprise churn under +20% renewal pricing.',
      urls: ['https://example.org/pricing-benchmark'],
      documents: [{ filename: 'memo.md', text: 'Enterprise renewals rise 20% in Q3.' }],
    }))

    // Saved pill appears in Quick Start strip
    const customBtn = wrapper.find('.starter-pill-custom')
    expect(customBtn.exists()).toBe(true)
    expect(customBtn.text()).toContain('Q3 Pricing Playbook')
    expect(customBtn.text()).toContain('Custom')

    // Clear fields, then reload template via 1-click pill
    await wrapper.find('textarea[aria-label="Simulation prompt"]').setValue('')
    await wrapper.find('#home-source-urls').setValue('')
    await customBtn.trigger('click')
    await flushPromises()

    expect(graphMocks.getScenarioTemplate).toHaveBeenCalledWith('tmpl_abcdef012345')
    expect(wrapper.find('textarea[aria-label="Simulation prompt"]').element.value).toContain('+20% renewal pricing')
    expect(wrapper.find('#home-source-urls').element.value).toContain('https://example.org/pricing-benchmark')

    // Delete saved template
    await wrapper.find('.starter-pill-delete').trigger('click')
    await flushPromises()
    expect(graphMocks.deleteScenarioTemplate).toHaveBeenCalledWith('tmpl_abcdef012345')
    expect(wrapper.find('.starter-pill-custom').exists()).toBe(false)
  })

  it('auto-opens Parallel 2-Model mode via ?mode=parallel, validates distinct models, launches both, and auto-compares with Slides export', async () => {
    reportMocks.getModelDiffCandidates.mockResolvedValue({
      success: true,
      data: {
        total: 1,
        reports: [
          { report_id: 'rep_seed', simulation_id: 'sim_1', title: 'Seed Report', llm_provider: 'venice', llm_model: 'deepseek-v4', quality_score: 95 },
        ],
      },
    })
    reportMocks.getModelDiffProviders.mockResolvedValue({
      success: true,
      data: {
        total: 2,
        providers: [
          { provider: 'venice', label: 'Venice AI', default_model: 'deepseek-v4', suggested_models: ['deepseek-v4'], is_default: true },
          { provider: 'minimax', label: 'MiniMax', default_model: 'MiniMax-M3', suggested_models: ['MiniMax-M3'], is_default: false },
        ],
      },
    })
    reportMocks.runParallelModelComparison.mockResolvedValue({
      success: true,
      data: {
        batch_id: 'par_123456',
        source_report_id: 'rep_seed',
        simulation_id: 'sim_1',
        runs: [
          { side: 'left', report_id: 'rep_par_a', task_id: 't_a', provider: 'venice', label: 'Venice AI', model: 'deepseek-v4', status: 'pending' },
          { side: 'right', report_id: 'rep_par_b', task_id: 't_b', provider: 'minimax', label: 'MiniMax', model: 'MiniMax-M3', status: 'pending' },
        ],
      },
    })
    reportMocks.getReportProgress.mockImplementation((reportId) =>
      Promise.resolve({
        success: true,
        data: { report_id: reportId, status: 'completed', progress: 100, message: 'Complete' },
      })
    )
    reportMocks.compareModels.mockResolvedValue({
      success: true,
      data: {
        left: { report_id: 'rep_par_a', simulation_id: 'sim_1', title: 'Venice Parallel', llm_provider: 'venice', llm_model: 'deepseek-v4', report_mode: 'prediction', report_depth: 'fast', quality_score: 96, elapsed_seconds: 14, section_count: 4, word_count: 2500, validation_issue_count: 0 },
        right: { report_id: 'rep_par_b', simulation_id: 'sim_1', title: 'MiniMax Parallel', llm_provider: 'minimax', llm_model: 'MiniMax-M3', report_mode: 'prediction', report_depth: 'fast', quality_score: 94, elapsed_seconds: 18, section_count: 4, word_count: 2600, validation_issue_count: 0 },
        scope_match: { same_simulation: true, same_graph: true, same_provider: false, same_model: false },
        consensus: { score: 82, band: 'high', signals_used: 4 },
        alerts: [],
        forecast_comparison: { available: false, outcomes: [] },
        stance_comparison: { evaluated_count: 1, agreed_count: 1, flipped_count: 0, agreement_ratio: 1, stakeholders: [] },
        grounding_comparison: { left_citation_count: 2, right_citation_count: 2, shared_citations: ['doc_1'], left_only_citations: [], right_only_citations: [], citation_jaccard: 1.0 },
        section_comparison: { left_sections: ['Summary'], right_sections: ['Summary'], shared_themes: ['pricing'], lexical_jaccard: 0.7 },
        consensus_brief: {
          title: 'Multi-Model Consensus Brief: Venice Parallel',
          consensus_score: 82,
          consensus_band: 'high',
          band_label: 'Strong Cross-Model Consensus',
          models: { left: 'venice · deepseek-v4', right: 'minimax · MiniMax-M3' },
          executive_verdict: 'Both models converged.',
          agreements: [{ title: 'Stances aligned', detail: '100% stakeholder overlap.' }],
          divergences: [],
          recommended_checks: ['Check doc_1.'],
          honesty_notice: 'Exploratory analysis only.',
        },
      },
    })

    const router = createTestRouter('/compare-models?left=rep_seed&mode=parallel')
    await router.isReady()
    const wrapper = mount(ModelCompareView, { global: { plugins: [router] } })
    await flushPromises()

    // Auto-opened in Parallel mode with two distinct providers pre-selected
    expect(wrapper.find('.runner-card').exists()).toBe(true)
    expect(wrapper.find('select[aria-label="Parallel Provider A"]').element.value).toBe('venice')
    expect(wrapper.find('select[aria-label="Parallel Provider B"]').element.value).toBe('minimax')

    // Confirmation required
    const launchBtn = wrapper.find('.runner-actions .btn-primary')
    expect(launchBtn.attributes('disabled')).toBeDefined()
    await wrapper.find('input[aria-label="Authorize parallel two-model run"]').setValue(true)
    expect(launchBtn.attributes('disabled')).toBeUndefined()

    // Launch both in parallel; refreshed candidates include both finished reports
    reportMocks.getModelDiffCandidates.mockResolvedValue({
      success: true,
      data: {
        total: 3,
        reports: [
          { report_id: 'rep_seed', simulation_id: 'sim_1', title: 'Seed Report', llm_provider: 'venice', llm_model: 'deepseek-v4' },
          { report_id: 'rep_par_a', simulation_id: 'sim_1', title: 'Venice Parallel', llm_provider: 'venice', llm_model: 'deepseek-v4' },
          { report_id: 'rep_par_b', simulation_id: 'sim_1', title: 'MiniMax Parallel', llm_provider: 'minimax', llm_model: 'MiniMax-M3' },
        ],
      },
    })
    await launchBtn.trigger('click')
    await flushPromises()

    expect(reportMocks.runParallelModelComparison).toHaveBeenCalledWith(expect.objectContaining({
      source_report_id: 'rep_seed',
      confirmed: true,
      targets: [
        { provider: 'venice', model: 'deepseek-v4' },
        { provider: 'minimax', model: 'MiniMax-M3' },
      ],
    }))
    expect(reportMocks.compareModels).toHaveBeenCalledWith('rep_par_a', 'rep_par_b')

    const slidesLink = wrapper.find('a.brief-slides-btn')
    expect(slidesLink.exists()).toBe(true)
    expect(slidesLink.attributes('href')).toContain('/api/report/compare-models/brief?left=rep_par_a&right=rep_par_b&format=slides')
  })

  it('exposes Export Slides (.html / PDF) and Parallel 2-Model Brief CTA on Step4Report', async () => {
    reportMocks.getReport.mockResolvedValue({
      success: true,
      data: {
        report_id: 'rep_done_1',
        simulation_id: 'sim_1',
        status: 'completed',
        outline: {
          title: 'Completed Stress Test',
          summary: 'Summary text.',
          sections: [{ title: 'Overview', content: 'Section content.' }],
        },
        markdown_content: '# Completed Stress Test\n\n## Overview\nSection content.',
      },
    })
    reportMocks.getReportProgress.mockResolvedValue({
      success: true,
      data: { status: 'completed', effective_status: 'completed', terminal: true, progress: 100 },
    })

    const router = createTestRouter('/report/rep_done_1')
    await router.isReady()
    const pushSpy = vi.spyOn(router, 'push')

    const wrapper = mount(Step4Report, {
      props: { reportId: 'rep_done_1', simulationId: 'sim_1', systemLogs: [] },
      global: {
        plugins: [router],
        stubs: { EvidenceDraftReview: true, ClaimEvidence: true, SafeMarkdown: true },
      },
    })
    await flushPromises()

    const slidesLink = wrapper.find('a.report-download-slides')
    expect(slidesLink.exists()).toBe(true)
    expect(slidesLink.attributes('href')).toContain('/api/report/rep_done_1/export/slides')

    const parallelBtn = wrapper.find('button.report-parallel-models')
    expect(parallelBtn.exists()).toBe(true)
    await parallelBtn.trigger('click')
    expect(pushSpy).toHaveBeenCalledWith({
      name: 'ModelCompare',
      query: { left: 'rep_done_1', mode: 'parallel' },
    })
  })

  it('preserves ?mode=parallel and auto-opens Parallel 2-Model drawer even when a same-simulation peer report already exists', async () => {
    reportMocks.getModelDiffCandidates.mockResolvedValue({
      success: true,
      data: {
        total: 2,
        reports: [
          { report_id: 'rep_existing_a', simulation_id: 'sim_shared', title: 'Existing A', llm_provider: 'venice', llm_model: 'deepseek-v4' },
          { report_id: 'rep_existing_b', simulation_id: 'sim_shared', title: 'Existing B', llm_provider: 'minimax', llm_model: 'MiniMax-M3' },
        ],
      },
    })
    reportMocks.getModelDiffProviders.mockResolvedValue({
      success: true,
      data: {
        total: 2,
        providers: [
          { provider: 'venice', label: 'Venice AI', default_model: 'deepseek-v4', suggested_models: ['deepseek-v4'], is_default: true },
          { provider: 'minimax', label: 'MiniMax', default_model: 'MiniMax-M3', suggested_models: ['MiniMax-M3'], is_default: false },
        ],
      },
    })
    reportMocks.compareModels.mockResolvedValue({
      success: true,
      data: {
        left: { report_id: 'rep_existing_a', simulation_id: 'sim_shared', title: 'Existing A', llm_provider: 'venice', llm_model: 'deepseek-v4', report_mode: 'prediction', report_depth: 'fast', quality_score: 95, elapsed_seconds: 15, section_count: 4, word_count: 2500, validation_issue_count: 0 },
        right: { report_id: 'rep_existing_b', simulation_id: 'sim_shared', title: 'Existing B', llm_provider: 'minimax', llm_model: 'MiniMax-M3', report_mode: 'prediction', report_depth: 'fast', quality_score: 93, elapsed_seconds: 20, section_count: 4, word_count: 2400, validation_issue_count: 0 },
        scope_match: { same_simulation: true, same_graph: true, same_provider: false, same_model: false },
        consensus: { score: 75, band: 'moderate', signals_used: 4 },
        alerts: [],
        forecast_comparison: { available: false, outcomes: [] },
        stance_comparison: { evaluated_count: 0, agreed_count: 0, flipped_count: 0, stakeholders: [] },
        grounding_comparison: { left_citation_count: 1, right_citation_count: 1, shared_citations: ['doc_1'], left_only_citations: [], right_only_citations: [], citation_jaccard: 1 },
        section_comparison: { left_sections: [], right_sections: [], shared_themes: [], lexical_jaccard: 0.5 },
      },
    })

    const router = createTestRouter('/compare-models?left=rep_existing_a&mode=parallel')
    await router.isReady()
    const wrapper = mount(ModelCompareView, { global: { plugins: [router] } })
    await flushPromises()

    expect(reportMocks.compareModels).toHaveBeenCalledWith('rep_existing_a', 'rep_existing_b')
    expect(wrapper.find('.runner-card').exists()).toBe(true)
    expect(wrapper.find('select[aria-label="Parallel Provider A"]').exists()).toBe(true)
    expect(router.currentRoute.value.query.mode).toBe('parallel')
  })
})
