<script setup lang="ts">
import { computed, ref } from 'vue'
import type { BucketItem } from '../types'

const props = withDefaults(
  defineProps<{
    items: readonly BucketItem[]
    categories?: readonly string[]
    editable?: boolean
    labels?: Partial<Record<string, string>>
  }>(),
  { categories: () => ['date', 'trip', 'experience', 'home', 'food'], editable: false, labels: () => ({}) },
)
const emit = defineEmits<{
  toggle: [id: number | string, done: boolean]
  add: [item: { title: string; category: string; cost: number }]
  remove: [id: number | string]
}>()

const t = computed<Record<string, string>>(() => ({
  all: 'All',
  open: 'open',
  done: 'done',
  placeholder: 'New idea …',
  add: 'Add',
  remove: 'Remove',
  empty: 'No ideas yet',
  date: 'Date',
  trip: 'Trip',
  experience: 'Experience',
  home: 'Home',
  food: 'Food',
  ...(props.labels as Record<string, string>),
}))
const ICONS: Record<string, string> = {
  date: 'mdi-glass-wine',
  trip: 'mdi-airplane',
  experience: 'mdi-star-outline',
  home: 'mdi-home-heart',
  food: 'mdi-silverware-fork-knife',
}
const filter = ref<string | null>(null)
const title = ref('')
const category = ref(props.categories[0] ?? 'date')
const cost = ref(1)
const rows = computed(() =>
  props.items
    .filter((i) => filter.value === null || i.category === filter.value)
    .slice()
    .sort((a, b) => Number(a.done) - Number(b.done)),
)
const progress = computed(() => ({ done: props.items.filter((i) => i.done).length, total: props.items.length }))

function add(): void {
  const value = title.value.trim()
  if (!value) return
  emit('add', { title: value.slice(0, 120), category: category.value, cost: cost.value })
  title.value = ''
}
</script>

<template>
  <section class="bucket">
    <div class="bucket__head">
      <div class="bucket__filters" role="group">
        <button type="button" class="bucket__chip" :class="{ 'bucket__chip--active': filter === null }" @click="filter = null">{{ t.all }}</button>
        <button
          v-for="c in categories"
          :key="c"
          type="button"
          class="bucket__chip"
          :class="{ 'bucket__chip--active': filter === c }"
          @click="filter = c"
        >
          {{ t[c] ?? c }}
        </button>
      </div>
      <span class="bucket__progress">{{ progress.done }} / {{ progress.total }} {{ t.done }}</span>
    </div>
    <form v-if="editable" class="bucket__form" @submit.prevent="add">
      <input v-model="title" :placeholder="t.placeholder" maxlength="120" class="bucket__input" data-testid="bucket-input" />
      <select v-model="category" class="bucket__input bucket__select" :aria-label="t.all">
        <option v-for="c in categories" :key="c" :value="c">{{ t[c] ?? c }}</option>
      </select>
      <select v-model.number="cost" class="bucket__input bucket__select" aria-label="cost">
        <option v-for="n in [0, 1, 2, 3]" :key="n" :value="n">{{ n === 0 ? '0' : '$'.repeat(n) }}</option>
      </select>
      <v-btn type="submit" size="small" variant="tonal" :disabled="!title.trim()" data-testid="bucket-add">{{ t.add }}</v-btn>
    </form>
    <p v-if="!rows.length" class="bucket__empty">{{ t.empty }}</p>
    <ul v-else class="bucket__list" role="list">
      <li v-for="i in rows" :key="i.id" class="bucket__row" :class="{ 'bucket__row--done': i.done }">
        <input
          type="checkbox"
          :checked="i.done"
          :disabled="!editable"
          :aria-label="i.title"
          :data-testid="`bucket-toggle-${i.id}`"
          @change="emit('toggle', i.id, !i.done)"
        />
        <span class="mdi bucket__icon" :class="ICONS[i.category] ?? 'mdi-star-outline'" aria-hidden="true" />
        <span class="bucket__title">{{ i.title }}</span>
        <span class="bucket__cost" :aria-label="`cost ${i.cost}`">{{ i.cost === 0 ? '' : '$'.repeat(i.cost) }}</span>
        <button v-if="editable" type="button" class="bucket__remove mdi mdi-close" :aria-label="`${t.remove} ${i.title}`" @click="emit('remove', i.id)" />
      </li>
    </ul>
  </section>
</template>

<style scoped>
.bucket {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.bucket__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.bucket__filters {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.bucket__chip {
  padding: 2px 8px;
  font: inherit;
  font-size: 0.75rem;
  color: inherit;
  background: none;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.25);
  border-radius: 12px;
  cursor: pointer;
}
.bucket__chip--active {
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
  background: rgb(var(--v-theme-primary, 25, 118, 210));
  border-color: transparent;
}
.bucket__progress {
  margin-left: auto;
  font-size: 0.75rem;
  opacity: 0.65;
}
.bucket__form {
  display: flex;
  gap: 6px;
  margin-top: 8px;
}
.bucket__input {
  flex: 1;
  min-width: 0;
  padding: 4px 8px;
  font: inherit;
  font-size: 0.875rem;
  color: inherit;
  background: transparent;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.3);
  border-radius: 4px;
}
.bucket__select {
  flex: 0 0 auto;
}
.bucket__empty {
  margin: 8px 0 0;
  opacity: 0.65;
}
.bucket__list {
  margin: 8px 0 0;
  padding: 0;
  list-style: none;
}
.bucket__row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 0;
  font-size: 0.875rem;
}
.bucket__row--done .bucket__title {
  text-decoration: line-through;
  opacity: 0.55;
}
.bucket__icon {
  opacity: 0.6;
}
.bucket__title {
  flex: 1;
}
.bucket__cost {
  font-size: 0.75rem;
  opacity: 0.6;
}
.bucket__remove {
  padding: 2px;
  font-size: 16px;
  color: inherit;
  background: none;
  border: 0;
  cursor: pointer;
  opacity: 0.5;
}
</style>
