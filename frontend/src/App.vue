<template>
  <DemoBanner v-if="demoMode" />
  <nav v-if="!demoMode && authenticationEnabled" aria-label="Account" class="account-bar">
    <a href="/auth/account">Account and sign out</a>
  </nav>
  <WorkflowControls v-if="!demoMode && (workflowResource || pendingId)" :resource="workflowResource" :pending-id="pendingId" />
  <router-view />
</template>

<script setup>
import './workflow.css'
import './styles/swiss-optical.css'
import { computed, defineAsyncComponent, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import WorkflowControls from './components/WorkflowControls.vue'
import pendingUpload from './store/pendingUpload'

const demoMode = Boolean(import.meta.env && import.meta.env.VITE_DEMO_MODE === 'true')
const DemoBanner = (import.meta.env && import.meta.env.VITE_DEMO_MODE === 'true')
  ? defineAsyncComponent(() => import('./components/DemoBanner.vue'))
  : null
const authenticationEnabled = ref(false)
onMounted(async () => {
  if (demoMode) return
  try {
    const response = await fetch('/auth/status')
    if (response.ok) authenticationEnabled.value = (await response.json()).enabled === true
  } catch { /* Local mode can continue without account navigation. */ }
})
const route = useRoute()
const workflowResource = computed(() => route.params.reportId ? `report:${route.params.reportId}`
  : route.params.simulationId ? `simulation:${route.params.simulationId}`
  : route.params.projectId && route.params.projectId !== 'new' ? `project:${route.params.projectId}` : null)
const pendingId = computed(() => route.params.projectId === 'new' ? pendingUpload.workflowId : null)
</script>

<style>
/* Global style reset & CrowdLens Swiss Optical Studio base tokens */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

#app {
  font-family: 'Inter', 'Space Grotesk', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  color: #1C1B1B;
  background-color: #FCF9F8;
}

.account-bar {
  padding: 8px 24px;
  text-align: right;
  background: #0D0E11;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  font-size: 0.82rem;
}

.account-bar a {
  color: #C7C6CA;
  text-decoration: none;
}

.account-bar a:hover {
  color: #F8F8F6;
}

#app:has(.demo-banner):has(.main-view) {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
}

#app:has(.demo-banner) .demo-banner {
  flex-shrink: 0;
}

#app:has(.demo-banner) .main-view {
  flex: 1 1 auto;
  min-height: 0;
  height: auto;
}

::-webkit-scrollbar {
  width: 8px;
  height: 8px;
}

::-webkit-scrollbar-track {
  background: #F6F3F2;
}

::-webkit-scrollbar-thumb {
  background: #313030;
  border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
  background: #0D0E11;
}

button {
  font-family: inherit;
}
</style>
