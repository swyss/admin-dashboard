<script setup lang="ts">
import { computed } from 'vue'
import type { SharedExpense } from '../types'
import { formatTime } from '../utils/format'

const props = withDefaults(
  defineProps<{
    expenses: readonly SharedExpense[]
    partnerA: string
    partnerB: string
    currency?: string
    /** Show settled expenses in the list */
    showSettled?: boolean
    editable?: boolean
    maxItems?: number
    locale?: string
    labels?: Partial<{ owes: string; even: string; paid: string; settle: string; remove: string; empty: string; share: string }>
  }>(),
  { currency: 'CHF', showSettled: false, editable: false, maxItems: 10, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ settle: []; remove: [id: number | string] }>()

const t = computed(() => ({
  owes: '{debtor} owes {creditor}',
  even: 'All settled',
  paid: 'paid',
  settle: 'Settle up',
  remove: 'Remove',
  empty: 'No open expenses',
  share: 'share',
  ...props.labels,
}))
const money = (v: number) => new Intl.NumberFormat(props.locale, { style: 'currency', currency: props.currency }).format(v)
// Cents as integers: no floating point drift in the balance
const summary = computed(() => {
  let paidA = 0
  let paidB = 0
  let owedA = 0
  for (const e of props.expenses) {
    if (e.settled) continue
    const cents = Math.round(e.amount * 100)
    if (e.paidBy === 'a') paidA += cents
    else paidB += cents
    owedA += Math.round((cents * e.shareA) / 100)
  }
  return { paidA: paidA / 100, paidB: paidB / 100, balance: (paidA - owedA) / 100 }
})
const message = computed(() => {
  const b = summary.value.balance
  if (Math.abs(b) < 0.005) return t.value.even
  const [debtor, creditor] = b > 0 ? [props.partnerB, props.partnerA] : [props.partnerA, props.partnerB]
  return `${t.value.owes.replace('{debtor}', debtor).replace('{creditor}', creditor)} ${money(Math.abs(b))}`
})
const rows = computed(() => props.expenses.filter((e) => props.showSettled || !e.settled).slice(0, props.maxItems))
</script>

<template>
  <section class="expense">
    <div class="expense__balance" data-testid="expense-balance">{{ message }}</div>
    <div class="expense__paid">
      <span>{{ partnerA }} {{ t.paid }} {{ money(summary.paidA) }}</span>
      <span>{{ partnerB }} {{ t.paid }} {{ money(summary.paidB) }}</span>
    </div>
    <p v-if="!rows.length" class="expense__empty">{{ t.empty }}</p>
    <ul v-else class="expense__list" role="list">
      <li v-for="e in rows" :key="e.id" class="expense__row" :class="{ 'expense__row--settled': e.settled }">
        <span class="expense__date">{{ formatTime(e.date, 'day', locale) }}</span>
        <span class="expense__title">
          {{ e.title }}
          <small>{{ e.paidBy === 'a' ? partnerA : partnerB }} · {{ t.share }} {{ e.shareA }}/{{ 100 - e.shareA }}</small>
        </span>
        <span class="expense__amount">{{ money(e.amount) }}</span>
        <button v-if="editable" type="button" class="expense__remove mdi mdi-close" :aria-label="`${t.remove} ${e.title}`" @click="emit('remove', e.id)" />
      </li>
    </ul>
    <v-btn
      v-if="editable && Math.abs(summary.balance) >= 0.005"
      size="small"
      variant="tonal"
      class="mt-2"
      data-testid="expense-settle"
      @click="emit('settle')"
    >
      {{ t.settle }}
    </v-btn>
  </section>
</template>

<style scoped>
.expense {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.expense__balance {
  font-size: 1.125rem;
  font-weight: 600;
}
.expense__paid {
  display: flex;
  gap: 16px;
  font-size: 0.75rem;
  opacity: 0.65;
}
.expense__empty {
  margin: 8px 0 0;
  opacity: 0.65;
}
.expense__list {
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
}
.expense__row {
  display: grid;
  grid-template-columns: 82px 1fr auto auto;
  align-items: center;
  gap: 8px;
  padding: 5px 0;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  font-size: 0.8125rem;
}
.expense__row--settled {
  opacity: 0.5;
}
.expense__date {
  opacity: 0.6;
}
.expense__title {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.expense__title small {
  opacity: 0.6;
}
.expense__remove {
  padding: 2px;
  font-size: 16px;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
  opacity: 0.5;
}
</style>
