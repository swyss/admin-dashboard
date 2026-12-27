<script setup lang="ts">
withDefaults(
  defineProps<{
    tags: Record<string, number>
    modelValue?: string | null
    allLabel?: string
  }>(),
  { modelValue: null, allLabel: 'All' },
)
const emit = defineEmits<{ 'update:modelValue': [tag: string | null] }>()
</script>

<template>
  <div class="tags" role="group">
    <button type="button" class="tags__chip" :class="{ 'tags__chip--active': modelValue === null }" :aria-pressed="modelValue === null" @click="emit('update:modelValue', null)">
      {{ allLabel }}
    </button>
    <button
      v-for="(count, tag) in tags"
      :key="tag"
      type="button"
      class="tags__chip"
      :class="{ 'tags__chip--active': modelValue === tag }"
      :aria-pressed="modelValue === tag"
      :data-testid="`tag-${tag}`"
      @click="emit('update:modelValue', modelValue === tag ? null : String(tag))"
    >
      #{{ tag }} <span class="tags__count">{{ count }}</span>
    </button>
  </div>
</template>

<style scoped>
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.tags__chip {
  padding: 1px 8px;
  font: inherit;
  font-size: 0.75rem;
  color: inherit;
  background: none;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), 0.25);
  border-radius: 12px;
  cursor: pointer;
}
.tags__chip--active {
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
  background: rgb(var(--v-theme-primary, 25, 118, 210));
  border-color: transparent;
}
.tags__count {
  opacity: 0.65;
}
</style>
