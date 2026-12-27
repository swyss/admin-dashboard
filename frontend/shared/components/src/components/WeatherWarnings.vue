<script setup lang="ts">
import { computed } from 'vue'
import type { WarningSeverity, WeatherWarningItem } from '../types'
import { formatTime } from '../utils/format'

const props = withDefaults(
  defineProps<{
    warnings: readonly WeatherWarningItem[]
    locale?: string
    timeZone?: string
    labels?: Partial<Record<WarningSeverity, string> & { empty: string; until: string; from: string; details: string; source: string }>
  }>(),
  { locale: undefined, timeZone: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  minor: 'Minor',
  moderate: 'Moderate',
  severe: 'Severe',
  extreme: 'Extreme',
  unknown: 'Warning',
  empty: 'No active warnings',
  from: 'from',
  until: 'until',
  details: 'Details',
  source: 'Source',
  ...props.labels,
}))
const RANK: Record<WarningSeverity, number> = { extreme: 0, severe: 1, moderate: 2, minor: 3, unknown: 4 }
const sorted = computed(() => props.warnings.slice().sort((a, b) => RANK[a.severity] - RANK[b.severity]))
const time = (v: string | null | undefined) => (v ? formatTime(v, 'datetime', props.locale, props.timeZone) : '')
const safeUrl = (url: string | null | undefined) => (url && url.startsWith('https://') ? url : null)
</script>

<template>
  <div class="wwarn">
    <p v-if="!sorted.length" class="wwarn__empty" data-testid="warnings-empty">{{ t.empty }}</p>
    <article
      v-for="w in sorted"
      :key="w.id"
      class="wwarn__item"
      :class="`wwarn__item--${w.severity}`"
      :data-testid="`warning-${w.severity}`"
    >
      <header class="wwarn__head">
        <span class="wwarn__level">{{ t[w.severity] }}</span>
        <strong class="wwarn__headline">{{ w.headline }}</strong>
      </header>
      <div class="wwarn__meta">
        <span v-if="w.area">{{ w.area }}</span>
        <span v-if="w.onset">{{ t.from }} {{ time(w.onset) }}</span>
        <span v-if="w.expires">{{ t.until }} {{ time(w.expires) }}</span>
        <span v-if="w.source">{{ t.source }}: {{ w.source }}</span>
      </div>
      <details v-if="w.description || w.instruction || safeUrl(w.url)" class="wwarn__details">
        <summary>{{ t.details }}</summary>
        <p v-if="w.description">{{ w.description }}</p>
        <p v-if="w.instruction">{{ w.instruction }}</p>
        <a v-if="safeUrl(w.url)" :href="safeUrl(w.url)!" target="_blank" rel="noopener noreferrer">{{ safeUrl(w.url) }}</a>
      </details>
    </article>
  </div>
</template>

<style scoped>
.wwarn {
  display: flex;
  flex-direction: column;
  gap: 8px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.wwarn__empty {
  margin: 0;
  font-size: 0.875rem;
  opacity: 0.65;
}
.wwarn__item {
  padding: 8px 12px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-left-width: 4px;
  border-radius: 4px;
}
.wwarn__item--minor,
.wwarn__item--unknown {
  border-left-color: rgb(var(--v-theme-info, 33, 150, 243));
}
.wwarn__item--moderate {
  border-left-color: #f0c419;
}
.wwarn__item--severe {
  border-left-color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.wwarn__item--extreme {
  border-left-color: rgb(var(--v-theme-error, 176, 0, 32));
}
.wwarn__head {
  display: flex;
  align-items: baseline;
  gap: 8px;
  flex-wrap: wrap;
}
.wwarn__level {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  opacity: 0.75;
}
.wwarn__headline {
  font-weight: 500;
}
.wwarn__meta {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin-top: 2px;
  font-size: 0.75rem;
  opacity: 0.7;
}
.wwarn__details {
  margin-top: 4px;
  font-size: 0.8125rem;
}
.wwarn__details summary {
  cursor: pointer;
  opacity: 0.75;
}
.wwarn__details p {
  margin: 4px 0;
  white-space: pre-line;
}
</style>
