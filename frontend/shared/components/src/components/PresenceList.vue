<script setup lang="ts">
import { computed } from 'vue'
import type { PresencePerson } from '../types'

const props = withDefaults(
  defineProps<{
    persons: PresencePerson[]
    locale?: string
    labels?: Partial<{ home: string; away: string; since: string; unknown: string }>
  }>(),
  { locale: undefined, labels: () => ({}) },
)

const t = computed(() => ({ home: 'Home', away: 'Away', since: 'since', unknown: 'Unknown', ...props.labels }))

const AWAY_STATES = new Set(['not_home', 'away'])
function stateText(state: string): string {
  if (state === 'home') return t.value.home
  if (AWAY_STATES.has(state)) return t.value.away
  return state === 'unknown' || state === 'unavailable' || !state ? t.value.unknown : state
}
const initials = (name: string) =>
  name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0]!.toUpperCase())
    .join('')

const sinceFmt = computed(() => new Intl.DateTimeFormat(props.locale, { weekday: 'short', hour: '2-digit', minute: '2-digit' }))
const sorted = computed(() =>
  [...props.persons].sort((a, b) => Number(b.state === 'home') - Number(a.state === 'home') || a.name.localeCompare(b.name)),
)
const homeCount = computed(() => props.persons.filter((p) => p.state === 'home').length)
</script>

<template>
  <div class="presence">
    <div class="presence__summary">{{ homeCount }} / {{ persons.length }} {{ t.home }}</div>
    <ul class="presence__list">
      <li v-for="p in sorted" :key="p.id" class="presence__row" :class="{ 'presence__row--home': p.state === 'home' }">
        <span class="presence__avatar" aria-hidden="true">{{ initials(p.name) }}</span>
        <span class="presence__name">{{ p.name }}</span>
        <span class="presence__state" data-testid="presence-state">
          {{ stateText(p.state) }}
          <small v-if="p.since" class="presence__since">{{ t.since }} {{ sinceFmt.format(Date.parse(p.since)) }}</small>
        </span>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.presence {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 240px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.875rem;
}
.presence__summary {
  font-size: 0.8125rem;
  opacity: 0.65;
}
.presence__list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.presence__row {
  display: grid;
  grid-template-columns: 32px 1fr auto;
  align-items: center;
  gap: 10px;
  padding: 6px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.presence__avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  font-size: 0.75rem;
  font-weight: 600;
  opacity: 0.6;
}
.presence__row--home .presence__avatar {
  border-color: rgb(var(--v-theme-success, 76, 175, 80));
  color: rgb(var(--v-theme-success, 76, 175, 80));
  opacity: 1;
}
.presence__state {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}
.presence__row--home .presence__state {
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
.presence__since {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  opacity: 0.55;
  font-size: 0.75rem;
}
</style>
