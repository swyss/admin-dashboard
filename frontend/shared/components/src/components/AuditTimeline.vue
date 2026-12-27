<script setup lang="ts">
import { computed } from 'vue'
import type { AuditEvent } from '../types'
import { formatTime, toDate } from '../utils/format'

const props = withDefaults(
  defineProps<{
    events: readonly AuditEvent[]
    maxItems?: number
    actionLabels?: Record<string, string>
    locale?: string
    timeZone?: string
    emptyLabel?: string
  }>(),
  { maxItems: 100, actionLabels: () => ({}), locale: undefined, timeZone: undefined, emptyLabel: 'No events' },
)

// Group by calendar day (newest first)
const days = computed(() => {
  const groups: { day: string; label: string; events: AuditEvent[] }[] = []
  for (const e of props.events.slice(0, props.maxItems)) {
    const date = toDate(e.at)
    const day = date.toDateString()
    let group = groups.at(-1)
    if (!group || group.day !== day) {
      group = {
        day,
        label: new Intl.DateTimeFormat(props.locale, { weekday: 'long', day: 'numeric', month: 'long', timeZone: props.timeZone }).format(date),
        events: [],
      }
      groups.push(group)
    }
    group.events.push(e)
  }
  return groups
})
</script>

<template>
  <p v-if="!events.length" class="audit__empty">{{ emptyLabel }}</p>
  <div v-else class="audit">
    <section v-for="d in days" :key="d.day" class="audit__day">
      <h4 class="audit__date">{{ d.label }}</h4>
      <ol class="audit__list">
        <li v-for="e in d.events" :key="e.id" class="audit__item" :class="`audit__item--${e.level}`">
          <span class="audit__time">{{ formatTime(e.at, 'time', locale, timeZone) }}</span>
          <span class="audit__dot" aria-hidden="true" />
          <div class="audit__body">
            <div>
              <strong v-if="e.subject">{{ e.subject }}</strong>
              <span class="audit__action">{{ actionLabels[e.action] ?? e.action }}</span>
            </div>
            <div class="audit__message">{{ e.message }}</div>
            <div class="audit__actor">{{ e.actor }}</div>
          </div>
        </li>
      </ol>
    </section>
  </div>
</template>

<style scoped>
.audit {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.audit__empty {
  margin: 0;
  opacity: 0.65;
}
.audit__date {
  margin: 8px 0 4px;
  font-size: 0.75rem;
  font-weight: 500;
  text-transform: uppercase;
  opacity: 0.6;
}
.audit__list {
  margin: 0;
  padding: 0;
  list-style: none;
}
.audit__item {
  position: relative;
  display: grid;
  grid-template-columns: 44px 14px 1fr;
  gap: 6px;
  padding: 4px 0;
  font-size: 0.8125rem;
}
.audit__item::before {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 56px;
  width: 1px;
  content: '';
  background: rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.audit__time {
  opacity: 0.6;
  font-variant-numeric: tabular-nums;
}
.audit__dot {
  z-index: 1;
  width: 9px;
  height: 9px;
  margin: 4px 0 0 1px;
  border-radius: 50%;
  background: rgb(var(--v-theme-info, 33, 150, 243));
}
.audit__item--warning .audit__dot {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.audit__item--error .audit__dot {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.audit__action {
  margin-left: 6px;
  font-size: 0.75rem;
  opacity: 0.6;
}
.audit__actor {
  font-size: 0.75rem;
  opacity: 0.5;
}
</style>
