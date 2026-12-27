<script setup lang="ts">
import type { CategoryAmount } from '../types'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{ categories: readonly CategoryAmount[]; currency?: string; locale?: string; emptyLabel?: string; maxItems?: number }>(),
  { currency: 'CHF', locale: undefined, emptyLabel: 'No expenses', maxItems: 10 },
)
const money = (v: number) => new Intl.NumberFormat(props.locale, { style: 'currency', currency: props.currency, maximumFractionDigits: 0 }).format(v)
</script>

<template>
  <p v-if="!categories.length" class="cats__empty">{{ emptyLabel }}</p>
  <ul v-else class="cats" role="list">
    <li v-for="c in categories.slice(0, maxItems)" :key="c.category" class="cats__row" :data-testid="`category-${c.category}`">
      <span class="cats__name">{{ c.category }}</span>
      <span class="cats__track"><span :style="{ width: `${Math.max(1, c.share * 100)}%` }" /></span>
      <span class="cats__value">{{ money(c.amount) }}</span>
      <span class="cats__share">{{ formatNumber(c.share * 100, 0, locale) }} %</span>
    </li>
  </ul>
</template>

<style scoped>
.cats {
  min-width: 260px;
  margin: 0;
  padding: 0;
  list-style: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-variant-numeric: tabular-nums;
}
.cats__empty {
  margin: 0;
  opacity: 0.6;
}
.cats__row {
  display: grid;
  grid-template-columns: minmax(80px, 120px) 1fr auto 40px;
  align-items: center;
  gap: 8px;
  padding: 4px 0;
  font-size: 0.8125rem;
}
.cats__name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.cats__track {
  height: 8px;
  overflow: hidden;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.07);
}
.cats__track span {
  display: block;
  height: 100%;
  background: rgb(var(--v-theme-primary, 25, 118, 210));
}
.cats__value {
  text-align: right;
}
.cats__share {
  text-align: right;
  opacity: 0.6;
}
</style>
