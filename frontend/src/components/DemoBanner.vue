<template>
  <aside class="demo-banner" aria-label="Static interactive demo navigation">
    <div class="demo-banner-brand">
      <span class="demo-pill">STATIC DEMO</span>
      <span class="demo-caption">Fictional Project Atlas scenario · 0 LLM calls</span>
    </div>
    <nav class="demo-nav" aria-label="Demo steps">
      <router-link class="demo-link" to="/" exact-active-class="is-active">Overview</router-link>
      <router-link class="demo-link" :to="`/process/${DEMO_IDS.projectId}`" active-class="is-active">1 Graph</router-link>
      <router-link class="demo-link" :to="`/simulation/${DEMO_IDS.simulationId}`" exact-active-class="is-active">2 Personas</router-link>
      <router-link class="demo-link" :to="`/simulation/${DEMO_IDS.simulationId}/start`" active-class="is-active">3 Simulation</router-link>
      <router-link class="demo-link" :to="`/report/${DEMO_IDS.evidenceReportId}`" active-class="is-active">4 Evidence Report</router-link>
      <router-link class="demo-link" :to="`/report/${DEMO_IDS.forecastReportId}`" active-class="is-active">4b Forecast Mode</router-link>
      <router-link class="demo-link" :to="`/interaction/${DEMO_IDS.evidenceReportId}`" active-class="is-active">5 Ask &amp; Survey</router-link>
      <router-link class="demo-link" :to="`/case/${DEMO_IDS.caseId}/compare`" active-class="is-active">Case Diff</router-link>
    </nav>
    <a
      class="demo-install-link"
      href="https://github.com/alinojoumi8/crowdlens#readme"
      target="_blank"
      rel="noopener noreferrer"
    >
      Run Locally ↗
    </a>
  </aside>
</template>

<script setup>
import { DEMO_IDS } from '../demo/demoConfig'
</script>

<style scoped>
.demo-banner {
  min-height: 44px;
  background: #16171C;
  color: #F8F8F6;
  border-bottom: 1px solid rgba(255, 255, 255, 0.10);
  padding: 6px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  font-family: 'JetBrains Mono', ui-monospace, monospace;
  font-size: 11.5px;
  z-index: 200;
}

.demo-banner-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 0 1 auto;
  min-width: 0;
  flex-wrap: wrap;
}

.demo-pill {
  background: #D83900;
  color: #FFFFFF;
  font-weight: 700;
  letter-spacing: 0.06em;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 10px;
}

.demo-caption {
  color: #C7C6CA;
  font-size: 11px;
  max-width: 100%;
  overflow-wrap: anywhere;
}

.demo-nav {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-wrap: wrap;
}

.demo-link {
  color: #E3E2E6;
  text-decoration: none;
  padding: 4px 9px;
  border-radius: 9999px;
  font-size: 11px;
  font-weight: 500;
  transition: background 0.15s ease, color 0.15s ease;
}

.demo-link:hover {
  background: rgba(255, 255, 255, 0.10);
  color: #FFFFFF;
}

.demo-link.is-active {
  background: #FFFFFF;
  color: #0D0E11;
  font-weight: 700;
}

.demo-install-link {
  color: #FFB5A0;
  text-decoration: none;
  font-size: 11px;
  font-weight: 600;
  white-space: nowrap;
}

.demo-install-link:hover {
  text-decoration: underline;
}

.demo-link:focus-visible,
.demo-install-link:focus-visible {
  outline: 2px solid #fbbf24;
  outline-offset: 2px;
}
</style>
