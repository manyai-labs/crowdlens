<template>
  <span class="cl-brand-lockup" :class="[`cl-brand--${theme}`, `cl-brand--${size}`]">
    <svg
      class="cl-brand-emblem"
      :width="iconPx"
      :height="iconPx"
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M 32.00 19.04 C 38.68 21.89 43.99 27.20 46.84 33.88 C 43.99 40.56 38.68 45.87 32.00 48.72 C 25.32 45.87 20.01 40.56 17.16 33.88 C 20.01 27.20 25.32 21.89 32.00 19.04 Z"
        fill="#FF4500"
      />
      <path
        d="M 15.38 17.38 C 24.64 15.56 34.19 18.47 40.86 25.14 C 47.53 31.81 50.44 41.36 48.62 50.62 C 39.36 52.44 29.81 49.53 23.14 42.86 C 16.47 36.19 13.56 26.64 15.38 17.38 Z"
        :stroke="strokeColor"
        stroke-width="3.8"
        stroke-linejoin="round"
      />
      <path
        d="M 48.62 17.38 C 50.44 26.64 47.53 36.19 40.86 42.86 C 34.19 49.53 24.64 52.44 15.38 50.62 C 13.56 41.36 16.47 31.81 23.14 25.14 C 29.81 18.47 39.36 15.56 48.62 17.38 Z"
        :stroke="strokeColor"
        stroke-width="3.8"
        stroke-linejoin="round"
      />
      <circle cx="32" cy="9.8" r="3.6" :fill="strokeColor" />
      <circle cx="9.8" cy="38.2" r="3.6" :fill="strokeColor" />
      <circle cx="54.2" cy="38.2" r="3.6" :fill="strokeColor" />
    </svg>
    <span class="cl-brand-wordmark">CrowdLens</span>
    <span v-if="version" class="cl-brand-version">{{ version }}</span>
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  theme: {
    type: String,
    default: 'light',
    validator: (v) => ['light', 'dark'].includes(v),
  },
  size: {
    type: String,
    default: 'md',
    validator: (v) => ['sm', 'md', 'lg'].includes(v),
  },
  version: {
    type: String,
    default: '',
  },
})

const strokeColor = computed(() => (props.theme === 'dark' ? '#F8F8F6' : '#0D0E11'))
const iconPx = computed(() => (props.size === 'sm' ? 22 : props.size === 'lg' ? 32 : 26))
</script>

<style scoped>
.cl-brand-lockup {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  line-height: 1;
}

.cl-brand-emblem {
  flex-shrink: 0;
  display: block;
}

.cl-brand-wordmark {
  font-family: 'Space Grotesk', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  font-weight: 700;
  letter-spacing: -0.025em;
  font-size: 1.125rem;
}

.cl-brand--sm .cl-brand-wordmark {
  font-size: 1rem;
}

.cl-brand--lg .cl-brand-wordmark {
  font-size: 1.25rem;
}

.cl-brand--dark .cl-brand-wordmark {
  color: #F8F8F6;
}

.cl-brand--light .cl-brand-wordmark {
  color: #0D0E11;
}

.cl-brand-version {
  font-family: 'JetBrains Mono', ui-monospace, monospace;
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.04em;
  padding: 2px 8px;
  border-radius: 9999px;
}

.cl-brand--dark .cl-brand-version {
  background: rgba(255, 255, 255, 0.08);
  color: #C7C6CA;
  border: 1px solid rgba(255, 255, 255, 0.14);
}

.cl-brand--light .cl-brand-version {
  background: #F6F3F2;
  color: #5E5E62;
  border: 1px solid rgba(28, 27, 27, 0.12);
}
</style>
