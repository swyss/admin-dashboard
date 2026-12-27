<script setup lang="ts">
import { computed } from 'vue'
import type { LedgerRow } from '../types'
import { formatTime } from '../utils/format'

const props = withDefaults(
  defineProps<{
    entries: readonly LedgerRow[]
    currency?: string
    editable?: boolean
    locale?: string
    labels?: Partial<{
      date: string
      description: string
      category: string
      account: string
      amount: string
      expenses: string
      income: string
      balance: string
      empty: string
      edit: string
      remove: string
    }>
  }>(),
  { currency: 'CHF', editable: false, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ edit: [id: string]; remove: [id: string] }>()

const t = computed(() => ({
  date: 'Date',
  description: 'Description',
  category: 'Category',
  account: 'Account',
  amount: 'Amount',
  expenses: 'Expenses',
  income: 'Income',
  balance: 'Balance',
  empty: 'No entries',
  edit: 'Edit',
  remove: 'Remove',
  ...props.labels,
}))
const money = (v: number) => new Intl.NumberFormat(props.locale, { style: 'currency', currency: props.currency }).format(v)
// Cents as integers: no floating point drift in the sums
const totals = computed(() => {
  let expenses = 0
  let income = 0
  for (const e of props.entries) {
    const cents = Math.round(e.amount * 100)
    if (e.kind === 'income') income += cents
    else expenses += cents
  }
  return { expenses: expenses / 100, income: income / 100, balance: (income - expenses) / 100 }
})
</script>

<template>
  <p v-if="!entries.length" class="ledger__empty">{{ t.empty }}</p>
  <div v-else class="ledger">
    <table class="ledger__table">
      <thead>
        <tr>
          <th scope="col">{{ t.date }}</th>
          <th scope="col">{{ t.description }}</th>
          <th scope="col">{{ t.category }}</th>
          <th scope="col" class="ledger__hide-sm">{{ t.account }}</th>
          <th scope="col" class="ledger__num">{{ t.amount }}</th>
          <th v-if="editable" scope="col" />
        </tr>
      </thead>
      <tbody>
        <tr v-for="e in entries" :key="e.id" :data-testid="`ledger-${e.id}`">
          <td class="ledger__date">{{ formatTime(e.date, 'day', locale) }}</td>
          <td>{{ e.description }}</td>
          <td><span class="ledger__cat">{{ e.category }}</span></td>
          <td class="ledger__hide-sm ledger__muted">{{ e.account }}</td>
          <td class="ledger__num" :class="e.kind === 'income' ? 'ledger__in' : ''">{{ e.kind === 'income' ? '+' : '−' }}{{ money(e.amount) }}</td>
          <td v-if="editable" class="ledger__actions">
            <button type="button" class="mdi mdi-pencil" :aria-label="`${t.edit} ${e.description}`" @click="emit('edit', e.id)" />
            <button type="button" class="mdi mdi-close" :aria-label="`${t.remove} ${e.description}`" @click="emit('remove', e.id)" />
          </td>
        </tr>
      </tbody>
      <tfoot>
        <tr>
          <td colspan="3">{{ t.expenses }} {{ money(totals.expenses) }} · {{ t.income }} {{ money(totals.income) }}</td>
          <td class="ledger__hide-sm" />
          <td class="ledger__num" :class="totals.balance >= 0 ? 'ledger__in' : 'ledger__out'" data-testid="ledger-balance">
            {{ t.balance }} {{ money(totals.balance) }}
          </td>
          <td v-if="editable" />
        </tr>
      </tfoot>
    </table>
  </div>
</template>

<style scoped>
.ledger {
  overflow-x: auto;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.ledger__empty {
  margin: 0;
  opacity: 0.6;
}
.ledger__table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
}
.ledger__table th {
  font-weight: 500;
  text-align: left;
  opacity: 0.65;
}
.ledger__table th,
.ledger__table td {
  padding: 5px 8px;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.ledger__table tfoot td {
  font-weight: 600;
  border-bottom: 0;
}
.ledger__num {
  text-align: right !important;
  white-space: nowrap;
}
.ledger__date {
  white-space: nowrap;
  opacity: 0.7;
}
.ledger__cat {
  padding: 0 6px;
  font-size: 0.75rem;
  border-radius: 8px;
  background: rgba(var(--v-theme-primary, 25, 118, 210), 0.1);
}
.ledger__muted {
  opacity: 0.6;
}
.ledger__in {
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
.ledger__out {
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.ledger__actions {
  white-space: nowrap;
}
.ledger__actions button {
  padding: 0 3px;
  font-size: 15px;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
  opacity: 0.5;
}
@media (max-width: 600px) {
  .ledger__hide-sm {
    display: none;
  }
}
</style>
