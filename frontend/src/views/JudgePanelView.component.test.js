import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createRouter, createMemoryHistory } from 'vue-router'
import JudgePanelView from './JudgePanelView.vue'
import Step4Report from '../components/Step4Report.vue'

const reportMocks = vi.hoisted(() => ({
  getJudgePanelPresets: vi.fn(),
  getReportJudgePanel: vi.fn(),
  runReportJudgePanel: vi.fn(),
  getReport: vi.fn(),
  getReportProgress: vi.fn(),
  getAgentLog: vi.fn(),
  getConsoleLog: vi.fn(),
  generateReport: vi.fn(),
  resumeReport: vi.fn(),
  regenerateReportSection: vi.fn(),
  getReportRevisions: vi.fn(),
}))

const graphMocks = vi.hoisted(() => ({
  benchmarkGraphEmbeddings: vi.fn(),
  getGraphQuality: vi.fn(),
  reembedGraph: vi.fn(),
}))

vi.mock('../api/report', () => ({
  getJudgePanelPresets: reportMocks.getJudgePanelPresets,
  getReportJudgePanel: reportMocks.getReportJudgePanel,
  runReportJudgePanel: reportMocks.runReportJudgePanel,
  getReportSlidesExportUrl: (id) => `/api/report/${encodeURIComponent(id)}/export/slides`,
  getReport: reportMocks.getReport,
  getReportProgress: reportMocks.getReportProgress,
  getAgentLog: reportMocks.getAgentLog,
  getConsoleLog: reportMocks.getConsoleLog,
  generateReport: reportMocks.generateReport,
  resumeReport: reportMocks.resumeReport,
  regenerateReportSection: reportMocks.regenerateReportSection,
  getReportRevisions: reportMocks.getReportRevisions,
}))

vi.mock('../api/graph', () => ({
  benchmarkGraphEmbeddings: graphMocks.benchmarkGraphEmbeddings,
  getGraphQuality: graphMocks.getGraphQuality,
  reembedGraph: graphMocks.reembedGraph,
}))

const SAMPLE_CATALOG = {
  judges: [
    { judge_id: 'value_moat_allocator', name: 'Value & Moat Capital Allocator', short_label: 'Moat & Value', code: 'J1', lens: 'Durable moat & unit economics', badge_color: '#005DAA' },
    { judge_id: 'first_principles_operator', name: 'First-Principles Growth Operator', short_label: '1st Principles', code: 'J2', lens: '10x wedge & execution speed', badge_color: '#D83900' },
    { judge_id: 'adversarial_short_seller', name: 'Adversarial Short-Seller & Red-Teamer', short_label: 'Red-Team Skeptic', code: 'J3', lens: '90-day failure modes', badge_color: '#B91C1C' },
    { judge_id: 'customer_gtm_strategist', name: 'Customer & GTM Strategist', short_label: 'Customer & GTM', code: 'J4', lens: 'Buyer adoption & pricing', badge_color: '#047857' },
    { judge_id: 'regulatory_reputational_counsel', name: 'Regulatory & Reputational Counsel', short_label: 'Legal & Trust', code: 'J5', lens: 'Legal exposure & PR trust', badge_color: '#6D28D9' },
    { judge_id: 'systems_resilience_architect', name: 'Systems & Resilience Architect', short_label: 'Systems Scale', code: 'J6', lens: 'Second-order scale & reversibility', badge_color: '#0F766E' },
  ],
  presets: [
    { preset_id: 'product_launch_board', name: 'Product Launch Board', tagline: 'Moat, wedge, GTM & bear case', judge_ids: ['value_moat_allocator', 'first_principles_operator', 'customer_gtm_strategist', 'adversarial_short_seller'] },
    { preset_id: 'pricing_monetization_committee', name: 'Pricing & Monetization Committee', tagline: 'Margin & churn traps', judge_ids: ['value_moat_allocator', 'customer_gtm_strategist', 'adversarial_short_seller', 'regulatory_reputational_counsel'] },
    { preset_id: 'policy_regulatory_tribunal', name: 'Policy & Regulatory Tribunal', tagline: 'Policy enforcement & risk', judge_ids: ['regulatory_reputational_counsel', 'adversarial_short_seller', 'systems_resilience_architect', 'value_moat_allocator'] },
    { preset_id: 'market_entry_strategy_panel', name: 'Market Entry & Expansion Panel', tagline: 'Upside wedge & scale', judge_ids: ['first_principles_operator', 'value_moat_allocator', 'customer_gtm_strategist', 'systems_resilience_architect'] },
    { preset_id: 'crisis_reputation_war_council', name: 'Crisis & Reputation War Council', tagline: 'Trust recovery & containment', judge_ids: ['regulatory_reputational_counsel', 'adversarial_short_seller', 'customer_gtm_strategist', 'systems_resilience_architect'] },
    { preset_id: 'full_executive_board', name: 'Full 6-Judge Executive Board', tagline: 'All 6 lenses', judge_ids: ['value_moat_allocator', 'first_principles_operator', 'adversarial_short_seller', 'customer_gtm_strategist', 'regulatory_reputational_counsel', 'systems_resilience_architect'] },
  ],
}

function buildRouter(initialPath = '/report/rep_1/panel') {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'Home', component: { template: '<div>Home</div>' } },
      { path: '/report/:reportId', name: 'Report', component: { template: '<div>Report</div>' } },
      { path: '/report/:reportId/panel', name: 'JudgePanel', component: JudgePanelView, props: true },
      { path: '/compare-models', name: 'ModelCompare', component: { template: '<div>Compare</div>' } },
    ],
  })
  router.push(initialPath)
  return router
}

describe('AI Judge Panel (6 Judges, 6 Presets, Fast 2-Stage + Rebuttal Toggle)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    reportMocks.getJudgePanelPresets.mockResolvedValue({ success: true, data: SAMPLE_CATALOG })
    graphMocks.getGraphQuality.mockResolvedValue({ success: false })
    reportMocks.getAgentLog.mockResolvedValue({ success: true, data: { logs: [], from_line: 0 } })
    reportMocks.getConsoleLog.mockResolvedValue({ success: true, data: { logs: [], from_line: 0 } })
    reportMocks.getReportRevisions.mockResolvedValue({ success: true, data: [] })
  })

  it('renders 6 presets and 6 judges, supports Rebuttal toggle + explicit confirmation, and renders Chair ruling & scorecards on completion', async () => {
    reportMocks.getReportJudgePanel.mockResolvedValueOnce({
      success: true,
      data: { report_id: 'rep_1', report_title: 'Atlas Launch', exists: false, panel: null, active_task: null },
    })
    reportMocks.runReportJudgePanel.mockResolvedValue({
      success: true,
      data: {
        report_id: 'rep_1',
        task_id: 'task_jp_1',
        preset_id: 'full_executive_board',
        judge_ids: SAMPLE_CATALOG.presets[5].judge_ids,
        enable_rebuttal: true,
        status: 'pending',
      },
    })
    reportMocks.getReportJudgePanel.mockResolvedValue({
      success: true,
      data: {
        report_id: 'rep_1',
        report_title: 'Atlas Launch',
        exists: true,
        active_task: { task_id: 'task_jp_1', status: 'completed', progress: 100, message: 'Done' },
        panel: {
          report_id: 'rep_1',
          preset_name: 'Full 6-Judge Executive Board',
          enable_rebuttal: true,
          elapsed_seconds: 14.2,
          llm_model: 'deepseek-v4',
          honesty_notice: 'Simulated analytical perspectives.',
          chair_ruling: {
            final_verdict: 'conditional_go',
            final_verdict_label: 'Conditional Go',
            weighted_score: 72,
            score_spread: 24,
            consensus_level: 'split',
            vote_tally: { go: 2, conditional_go: 3, revise: 1, no_go: 0 },
            headline: 'Ship With Legacy Grandfathering Guardrail',
            executive_ruling: 'Proceed conditionally with a 12-month SMB price lock.',
            sharpest_clash: 'Growth Operator vs Red-Team Skeptic on migration churn.',
            dissent_summary: 'Watch forum backlash.',
            conditions_to_ship: ['Lock SMB prices 12 months.'],
          },
          judges: [
            {
              judge_id: 'adversarial_short_seller',
              name: 'Adversarial Short-Seller & Red-Teamer',
              code: 'J3',
              lens: '90-day failure modes',
              badge_color: '#B91C1C',
              status: 'completed',
              verdict: 'no_go',
              verdict_label: 'No-Go',
              score: 42,
              final_verdict: 'revise',
              final_verdict_label: 'Revise',
              final_score: 48,
              confidence: 'high',
              core_thesis: 'Watch legacy churn carefully.',
              strengths: ['Enterprise SSO pull.'],
              biggest_blind_spot: 'Community forum pushback.',
              condition_to_flip: 'Add 12-month grandfathering.',
              grounded_citations: ['doc_pricing_01'],
              unverified_references: [],
              rebuttal: {
                target_judge_name: 'First-Principles Growth Operator',
                rebuttal_summary: 'Nudging up 6 points with grandfathering.',
                score_delta: 6,
                revised_score: 48,
                revised_verdict: 'revise',
              },
            },
          ],
        },
      },
    })

    const router = buildRouter('/report/rep_1/panel')
    await router.isReady()
    const wrapper = mount(JudgePanelView, { props: { reportId: 'rep_1' }, global: { plugins: [router] } })
    await flushPromises()

    // 6 presets & 6 judges visible
    expect(wrapper.findAll('.preset-card').length).toBe(6)
    expect(wrapper.findAll('.judge-pick-card').length).toBe(6)

    // Pick Full 6-Judge Executive Board preset & toggle Rebuttal Round ON
    await wrapper.findAll('.preset-card')[5].trigger('click')
    await wrapper.find('input[aria-label="Enable Stage 2 Rebuttal Round"]').setValue(true)

    // Launch requires explicit authorization
    const launchBtn = wrapper.find('.launch-btn')
    expect(launchBtn.attributes('disabled')).toBeDefined()
    await wrapper.find('input[aria-label="Authorize AI Judge Panel run"]').setValue(true)
    expect(launchBtn.attributes('disabled')).toBeUndefined()

    await launchBtn.trigger('click')
    await flushPromises()

    expect(reportMocks.runReportJudgePanel).toHaveBeenCalledWith('rep_1', expect.objectContaining({
      preset_id: 'full_executive_board',
      enable_rebuttal: true,
      confirmed: true,
    }))
    expect(wrapper.find('.chair-ruling-card').exists()).toBe(true)
    expect(wrapper.text()).toContain('Conditional Go')
    expect(wrapper.text()).toContain('Ship With Legacy Grandfathering Guardrail')
    expect(wrapper.text()).toContain('Stage 2 Rebuttal')
    expect(wrapper.text()).toContain('+6 pts')
    expect(wrapper.text()).toContain('✓ doc_pricing_01')
  })

  it('wires Judge Panel entry button from Step4Report', async () => {
    reportMocks.getReport.mockResolvedValue({
      success: true,
      data: {
        report_id: 'rep_step4',
        simulation_id: 'sim_1',
        status: 'completed',
        outline: { title: 'Completed Report', summary: 'Summary.', sections: [{ title: 'Findings', content: 'Body.' }] },
      },
    })
    reportMocks.getReportProgress.mockResolvedValue({
      success: true,
      data: { status: 'completed', effective_status: 'completed', terminal: true, progress: 100 },
    })

    const router = buildRouter('/report/rep_step4')
    await router.isReady()
    const pushSpy = vi.spyOn(router, 'push')

    const wrapper = mount(Step4Report, {
      props: { reportId: 'rep_step4', simulationId: 'sim_1', systemLogs: [] },
      global: {
        plugins: [router],
        stubs: { EvidenceDraftReview: true, ClaimEvidence: true, SafeMarkdown: true },
      },
    })
    await flushPromises()

    const judgeBtn = wrapper.find('button.report-judge-panel')
    expect(judgeBtn.exists()).toBe(true)
    await judgeBtn.trigger('click')
    expect(pushSpy).toHaveBeenCalledWith({
      name: 'JudgePanel',
      params: { reportId: 'rep_step4' },
    })
  })
})
