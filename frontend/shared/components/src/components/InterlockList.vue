<script setup lang="ts">
import { computed } from 'vue'
import type { InterlockItem } from '../types'

const props = withDefaults(
  defineProps<{
    items: InterlockItem[]
    title?: string
    /** Shows the bypass switches (authorised users only) */
    canBypass?: boolean
    labels?: Partial<Record<'released' | 'blocked' | 'missing' | 'bypassed' | 'bypass' | 'ok' | 'notOk', string>>
  }>(),
  { title: '', canBypass: false, labels: () => ({}) },
)
const emit = defineEmits<{ bypass: [id: string, value: boolean] }>()

const t = computed(() => ({
  released: 'Released',
  blocked: 'Blocked',
  missing: 'conditions missing',
  bypassed: 'Bypassed',
  bypass: 'Bypass',
  ok: 'OK',
  notOk: 'Not met',
  ...props.labels,
}))
const missing = computed(() => props.items.filter((i) => !i.ok && !i.bypassed).length)
const bypassedCount = computed(() => props.items.filter((i) => i.bypassed).length)
const released = computed(() => missing.value === 0)
</script>

<template>
  <section class="ilk" :class="released ? 'ilk--released' : 'ilk--blocked'">
    <header class="ilk__head">
      <span class="ilk__lamp" aria-hidden="true" />
      <strong data-testid="interlock-summary">{{ released ? t.released : t.blocked }}</strong>
      <span v-if="title" class="ilk__title">{{ title }}</span>
      <span v-if="!released" class="ilk__count">{{ missing }} {{ t.missing }}</span>
      <span v-if="bypassedCount" class="ilk__bypass-count">{{ bypassedCount }} × {{ t.bypassed }}</span>
    </header>
    <ul class="ilk__list">
      <li
        v-for="item in items"
        :key="item.id"
        class="ilk__item"
        :class="{ 'ilk__item--bad': !item.ok, 'ilk__item--bypassed': item.bypassed }"
        :data-testid="`interlock-${item.id}`"
      >
        <span class="ilk__icon mdi" :class="item.ok ? 'mdi-check-circle-outline' : item.bypassed ? 'mdi-debug-step-over' : 'mdi-close-circle-outline'" />
        <span class="ilk__text">
          <span class="ilk__name">{{ item.name }}</span>
          <span v-if="item.detail" class="ilk__detail">{{ item.detail }}</span>
        </span>
        <span class="ilk__status">{{ item.bypassed ? t.bypassed : item.ok ? t.ok : t.notOk }}</span>
        <label v-if="canBypass" class="ilk__switch">
          <input
            type="checkbox"
            :checked="!!item.bypassed"
            :aria-label="`${t.bypass}: ${item.name}`"
            :data-testid="`bypass-${item.id}`"
            @change="emit('bypass', item.id, ($event.target as HTMLInputElement).checked)"
          />
          {{ t.bypass }}
        </label>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.ilk {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.8125rem;
  --ilk-ok: rgb(var(--v-theme-success, 76, 175, 80));
  --ilk-bad: rgb(var(--v-theme-error, 176, 0, 32));
  --ilk-warn: rgb(var(--v-theme-warning, 251, 140, 0));
}
.ilk__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.12);
}
.ilk__lamp {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--ilk-ok);
}
.ilk--blocked .ilk__lamp {
  background: var(--ilk-bad);
}
.ilk--blocked strong {
  color: var(--ilk-bad);
}
.ilk__title,
.ilk__count {
  opacity: 0.75;
}
.ilk__bypass-count {
  margin-left: auto;
  color: var(--ilk-warn);
}
.ilk__list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.ilk__item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 0;
  border-bottom: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.ilk__icon {
  font-size: 18px;
  color: var(--ilk-ok);
}
.ilk__item--bad .ilk__icon {
  color: var(--ilk-bad);
}
.ilk__item--bypassed .ilk__icon,
.ilk__item--bypassed .ilk__status {
  color: var(--ilk-warn);
}
.ilk__text {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}
.ilk__detail {
  font-size: 0.75rem;
  opacity: 0.65;
}
.ilk__status {
  font-size: 0.75rem;
  opacity: 0.8;
}
.ilk__item--bad:not(.ilk__item--bypassed) .ilk__status {
  color: var(--ilk-bad);
  opacity: 1;
}
.ilk__switch {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.75rem;
  cursor: pointer;
}
</style>
