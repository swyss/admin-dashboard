<script setup lang="ts">
import { computed, ref } from 'vue'
import type { AlarmEntry, Severity } from '../types'

const props = withDefaults(
  defineProps<{
    alarms: AlarmEntry[]
    /** Hides the acknowledge action */
    readonly?: boolean
    /** Shows the action but disables it (e.g. missing permission); reason as tooltip */
    acknowledgeDisabled?: boolean
    acknowledgeDisabledReason?: string
    /** IDs with an acknowledgement in progress */
    pending?: string[]
    /** Maximum number of rows (newest unacknowledged first) */
    maxItems?: number
    locale?: string
    labels?: Partial<Record<Severity, string> & { acknowledge: string; acknowledged: string; empty: string; all: string }>
  }>(),
  {
    readonly: false,
    acknowledgeDisabled: false,
    acknowledgeDisabledReason: '',
    pending: () => [],
    maxItems: 50,
    locale: undefined,
    labels: () => ({}),
  },
)

const emit = defineEmits<{ acknowledge: [id: string] }>()

const t = computed(() => ({
  critical: 'Critical',
  warning: 'Warning',
  info: 'Info',
  acknowledge: 'Acknowledge',
  acknowledged: 'acknowledged',
  empty: 'No alarms',
  all: 'All',
  ...props.labels,
}))

const SEVERITIES: Severity[] = ['critical', 'warning', 'info']
const RANK: Record<Severity, number> = { critical: 0, warning: 1, info: 2 }
const filter = ref<Severity | null>(null)

const toMillis = (time: string | number) => (typeof time === 'number' ? time : Date.parse(time))
const counts = computed(() =>
  Object.fromEntries(SEVERITIES.map((s) => [s, props.alarms.filter((a) => a.severity === s && !a.acknowledged).length])),
)

const rows = computed(() =>
  props.alarms
    .filter((a) => filter.value === null || a.severity === filter.value)
    .slice()
    .sort(
      (a, b) =>
        Number(Boolean(a.acknowledged)) - Number(Boolean(b.acknowledged)) ||
        RANK[a.severity] - RANK[b.severity] ||
        toMillis(b.time) - toMillis(a.time),
    )
    .slice(0, props.maxItems),
)

const timeFmt = computed(
  () => new Intl.DateTimeFormat(props.locale, { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
)
const formatTime = (time: string | number) => {
  const ms = toMillis(time)
  return Number.isFinite(ms) ? timeFmt.value.format(ms) : ''
}
</script>

<template>
  <div class="alarms">
    <div class="alarms__filter" role="toolbar">
      <button type="button" class="alarms__chip" :class="{ 'alarms__chip--on': filter === null }" @click="filter = null">
        {{ t.all }}
      </button>
      <button
        v-for="s in SEVERITIES"
        :key="s"
        type="button"
        class="alarms__chip"
        :class="{ 'alarms__chip--on': filter === s }"
        :data-testid="`alarm-filter-${s}`"
        @click="filter = filter === s ? null : s"
      >
        <span class="alarms__dot" :class="`alarms__dot--${s}`" />{{ t[s] }} {{ counts[s] }}
      </button>
    </div>
    <ul class="alarms__list" data-testid="alarm-rows">
      <li
        v-for="a in rows"
        :key="a.id"
        class="alarms__row"
        :class="[`alarms__row--${a.severity}`, { 'alarms__row--ack': a.acknowledged }]"
      >
        <span class="alarms__time">{{ formatTime(a.time) }}</span>
        <span class="alarms__text">
          <span class="alarms__message">{{ a.message }}</span>
          <span v-if="a.source" class="alarms__source">{{ a.source }}</span>
        </span>
        <span v-if="a.acknowledged" class="alarms__ack-state">{{ t.acknowledged }}</span>
        <span v-else-if="!readonly" :title="acknowledgeDisabled ? acknowledgeDisabledReason : undefined">
          <v-btn
            size="x-small"
            variant="text"
            :disabled="acknowledgeDisabled"
            :loading="pending.includes(a.id)"
            :data-testid="`alarm-ack-${a.id}`"
            @click="emit('acknowledge', a.id)"
          >
            {{ t.acknowledge }}
          </v-btn>
        </span>
      </li>
      <li v-if="rows.length === 0" class="alarms__empty">{{ t.empty }}</li>
    </ul>
  </div>
</template>

<style scoped>
.alarms {
  display: flex;
  flex-direction: column;
  gap: 8px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.875rem;
}
.alarms__filter {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.alarms__chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 2px 10px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  cursor: pointer;
  color: inherit;
  background: transparent;
}
.alarms__chip--on {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
}
.alarms__chip:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
}
.alarms__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.alarms__dot--critical,
.alarms__row--critical {
  --sev: var(--v-theme-error, 176, 0, 32);
}
.alarms__dot--warning,
.alarms__row--warning {
  --sev: var(--v-theme-warning, 251, 140, 0);
}
.alarms__dot--info,
.alarms__row--info {
  --sev: var(--v-theme-info, 33, 150, 243);
}
.alarms__dot {
  background: rgb(var(--sev));
}
.alarms__list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.alarms__row {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: center;
  gap: 12px;
  padding: 6px 8px;
  border-left: 3px solid rgb(var(--sev));
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.alarms__row--ack {
  opacity: 0.55;
}
.alarms__time {
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
  opacity: 0.65;
}
.alarms__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.alarms__source {
  font-size: 0.75rem;
  opacity: 0.6;
}
.alarms__ack-state {
  font-size: 0.75rem;
  opacity: 0.7;
}
.alarms__empty {
  padding: 12px 8px;
  opacity: 0.6;
}
</style>
