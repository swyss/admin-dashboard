<script setup lang="ts">
import { computed } from 'vue'
import type { BatchPhase, BatchState } from '../types'
import { formatTime } from '../utils/format'
import { clamp, formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    batchId?: string
    recipe?: string
    state?: BatchState
    phases: BatchPhase[]
    /** ISO timestamps */
    startedAt?: string | null
    estimatedEnd?: string | null
    locale?: string
    labels?: Partial<Record<BatchState | 'batch' | 'recipe' | 'started' | 'end' | 'progress', string>>
  }>(),
  { batchId: '', recipe: '', state: 'idle', startedAt: null, estimatedEnd: null, locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({
  idle: 'Idle',
  running: 'Running',
  held: 'Held',
  complete: 'Complete',
  aborted: 'Aborted',
  batch: 'Batch',
  recipe: 'Recipe',
  started: 'Started',
  end: 'Est. end',
  progress: 'Progress',
  ...props.labels,
}))
// Each phase has the same weight; done phases count fully
const overall = computed(() => {
  if (props.phases.length === 0) return 0
  const sum = props.phases.reduce((acc, p) => acc + (p.state === 'done' ? 1 : clamp(p.progress, 0, 1)), 0)
  return sum / props.phases.length
})
</script>

<template>
  <section class="batch" :class="`batch--${state}`">
    <header class="batch__head">
      <div class="batch__ids">
        <span v-if="batchId"><small>{{ t.batch }}</small> <strong>{{ batchId }}</strong></span>
        <span v-if="recipe"><small>{{ t.recipe }}</small> {{ recipe }}</span>
      </div>
      <span class="batch__state" data-testid="batch-state">{{ t[state] }}</span>
    </header>

    <div class="batch__overall" role="progressbar" :aria-label="t.progress" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="Math.round(overall * 100)">
      <span :style="{ width: `${overall * 100}%` }" />
    </div>
    <div class="batch__times">
      <span>{{ t.progress }} <strong data-testid="batch-progress">{{ formatNumber(overall * 100, 0, locale) }} %</strong></span>
      <span v-if="startedAt">{{ t.started }} {{ formatTime(startedAt, 'time', locale) }}</span>
      <span v-if="estimatedEnd && state === 'running'">{{ t.end }} {{ formatTime(estimatedEnd, 'time', locale) }}</span>
    </div>

    <ol class="batch__phases">
      <li v-for="phase in phases" :key="phase.id" class="batch__phase" :class="`batch__phase--${phase.state}`" :data-testid="`phase-${phase.id}`">
        <span class="batch__track" role="presentation"><span :style="{ width: `${(phase.state === 'done' ? 1 : clamp(phase.progress, 0, 1)) * 100}%` }" /></span>
        <span class="batch__name">{{ phase.name }}</span>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.batch {
  display: flex;
  flex-direction: column;
  gap: 8px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.8125rem;
  --batch-color: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.5);
}
.batch--running {
  --batch-color: rgb(var(--v-theme-success, 76, 175, 80));
}
.batch--held {
  --batch-color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.batch--complete {
  --batch-color: rgb(var(--v-theme-info, 33, 150, 243));
}
.batch--aborted {
  --batch-color: rgb(var(--v-theme-error, 176, 0, 32));
}
.batch__head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
}
.batch__ids {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 16px;
}
.batch__ids small {
  opacity: 0.65;
}
.batch__state {
  padding: 0 6px;
  border-radius: 3px;
  border: 1px solid var(--batch-color);
  color: var(--batch-color);
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
}
.batch__overall {
  height: 8px;
  border-radius: 4px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
}
.batch__overall span {
  display: block;
  height: 100%;
  border-radius: 4px;
  background: var(--batch-color);
  transition: width 0.4s;
}
.batch__times {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 16px;
  opacity: 0.85;
  font-variant-numeric: tabular-nums;
}
.batch__phases {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(80px, 1fr));
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.batch__phase {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.batch__track {
  height: 6px;
  border-radius: 3px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.1);
}
.batch__track span {
  display: block;
  height: 100%;
  border-radius: 3px;
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.batch__phase--active .batch__track span {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
}
.batch__phase--held .batch__track span {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.batch__phase--error .batch__track {
  background: rgba(var(--v-theme-error, 176, 0, 32), 0.3);
}
.batch__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 0.75rem;
}
.batch__phase--pending .batch__name {
  opacity: 0.55;
}
.batch__phase--active .batch__name {
  font-weight: 600;
}
</style>
