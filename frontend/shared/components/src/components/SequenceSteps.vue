<script setup lang="ts">
import { computed } from 'vue'
import type { SequenceStep } from '../types'
import { formatDuration } from '../utils/format'

const props = withDefaults(
  defineProps<{
    steps: SequenceStep[]
    /** Shows the transition conditions between the steps */
    showTransitions?: boolean
    /** Number shown in the first box (GRAFCET: initial step = double frame) */
    startNumber?: number
    labels?: Partial<Record<SequenceStep['state'] | 'empty', string>>
  }>(),
  { showTransitions: true, startNumber: 0, labels: () => ({}) },
)

const t = computed(() => ({
  pending: 'Waiting',
  active: 'Active',
  done: 'Done',
  error: 'Error',
  skipped: 'Skipped',
  empty: 'No steps',
  ...props.labels,
}))
const activeIndex = computed(() => props.steps.findIndex((s) => s.state === 'active' || s.state === 'error'))

function timeText(step: SequenceStep): string {
  const { elapsedS, durationS } = step
  if (elapsedS == null) return durationS == null ? '' : formatDuration(durationS)
  return durationS == null ? formatDuration(elapsedS) : `${formatDuration(elapsedS)} / ${formatDuration(durationS)}`
}
</script>

<template>
  <ol class="seq" :aria-label="activeIndex >= 0 ? `${steps[activeIndex]?.name}: ${t[steps[activeIndex]!.state]}` : undefined">
    <li v-if="steps.length === 0" class="seq__empty">{{ t.empty }}</li>
    <li v-for="(step, i) in steps" :key="step.id" class="seq__item" :class="`seq__item--${step.state}`" :data-testid="`step-${step.id}`">
      <div class="seq__step">
        <span class="seq__box" :class="{ 'seq__box--initial': i === 0 }">{{ startNumber + i }}</span>
        <div class="seq__body">
          <span class="seq__name">{{ step.name }}</span>
          <span class="seq__meta">
            <span class="seq__state">{{ t[step.state] }}</span>
            <span v-if="timeText(step)" class="seq__time">{{ timeText(step) }}</span>
          </span>
          <span v-if="step.state === 'active' && step.elapsedS != null && step.durationS" class="seq__progress" role="presentation">
            <span :style="{ width: `${Math.min(100, ((step.elapsedS ?? 0) / step.durationS) * 100)}%` }" />
          </span>
        </div>
      </div>
      <div v-if="showTransitions && i < steps.length - 1" class="seq__transition" :class="{ 'seq__transition--passed': step.state === 'done' || step.state === 'skipped' }">
        <span class="seq__bar" />
        <span v-if="step.transition" class="seq__condition">{{ step.transition }}</span>
      </div>
    </li>
  </ol>
</template>

<style scoped>
.seq {
  list-style: none;
  margin: 0;
  padding: 0;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.8125rem;
  --seq-line: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.35);
}
.seq__empty {
  opacity: 0.6;
}
.seq__step {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}
.seq__box {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border: 2px solid var(--seq-line);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.seq__box--initial {
  outline: 2px solid var(--seq-line);
  outline-offset: 2px;
}
.seq__item--active .seq__box {
  border-color: rgb(var(--v-theme-success, 76, 175, 80));
  background: rgb(var(--v-theme-success, 76, 175, 80));
  color: rgb(var(--v-theme-on-success, 255, 255, 255));
}
.seq__item--error .seq__box {
  border-color: rgb(var(--v-theme-error, 176, 0, 32));
  background: rgb(var(--v-theme-error, 176, 0, 32));
  color: rgb(var(--v-theme-on-error, 255, 255, 255));
}
.seq__item--done .seq__box {
  border-color: rgb(var(--v-theme-success, 76, 175, 80));
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
.seq__item--skipped .seq__box,
.seq__item--skipped .seq__name {
  opacity: 0.5;
}
.seq__body {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
  padding-top: 2px;
}
.seq__name {
  font-weight: 500;
}
.seq__meta {
  display: flex;
  gap: 8px;
  font-size: 0.75rem;
  opacity: 0.75;
}
.seq__item--error .seq__state {
  color: rgb(var(--v-theme-error, 176, 0, 32));
  font-weight: 600;
}
.seq__time {
  font-variant-numeric: tabular-nums;
}
.seq__progress {
  display: block;
  height: 3px;
  margin-top: 4px;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.12);
}
.seq__progress span {
  display: block;
  height: 100%;
  border-radius: 2px;
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.seq__transition {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 26px;
  margin-left: 15px;
  padding-left: 0;
  border-left: 2px solid var(--seq-line);
}
.seq__transition--passed {
  border-left-color: rgb(var(--v-theme-success, 76, 175, 80));
}
.seq__bar {
  width: 16px;
  height: 0;
  margin-left: -9px;
  border-top: 3px solid var(--seq-line);
}
.seq__condition {
  font-size: 0.75rem;
  font-family: ui-monospace, monospace;
  opacity: 0.75;
}
</style>
