<script setup lang="ts">
import { computed } from 'vue'
import type { SmartSceneData } from '../types'
import VendorBadge from './VendorBadge.vue'

const props = withDefaults(
  defineProps<{
    scenes: SmartSceneData[]
    editable?: boolean
    /** Scene currently being activated (shows progress) */
    busyId?: string | null
    groupByRoom?: boolean
    showVendor?: boolean
    labels?: Partial<Record<'empty' | 'other', string>>
  }>(),
  { editable: false, busyId: null, groupByRoom: true, showVendor: false, labels: () => ({}) },
)
const emit = defineEmits<{ activate: [id: string] }>()

const t = computed(() => ({ empty: 'No scenes', other: 'Whole home', ...props.labels }))
const groups = computed(() => {
  if (!props.groupByRoom) return [{ room: '', scenes: props.scenes }]
  const map = new Map<string, SmartSceneData[]>()
  for (const scene of props.scenes) {
    const key = scene.room ?? ''
    map.set(key, [...(map.get(key) ?? []), scene])
  }
  return [...map.entries()].map(([room, scenes]) => ({ room, scenes }))
})
/** Dark text on light scene colours (relative luminance, WCAG) */
function light(colors: string[] = []): boolean {
  if (colors.length === 0) return false
  const lum = colors.map((c) => {
    const [r, g, b] = [1, 3, 5].map((i) => {
      const v = parseInt(c.slice(i, i + 2), 16) / 255
      return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4
    }) as [number, number, number]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
  })
  return lum.reduce((a, b) => a + b, 0) / lum.length > 0.45
}
function background(colors: string[] = []): string {
  if (colors.length === 0) return 'linear-gradient(135deg, #9e9e9e, #616161)'
  if (colors.length === 1) return `linear-gradient(135deg, ${colors[0]}, ${colors[0]}cc)`
  return `linear-gradient(135deg, ${colors.join(', ')})`
}
</script>

<template>
  <div class="scenes">
    <p v-if="scenes.length === 0" class="scenes__empty">{{ t.empty }}</p>
    <section v-for="group in groups" :key="group.room" class="scenes__group">
      <h3 v-if="groupByRoom" class="scenes__room">{{ group.room || t.other }}</h3>
      <div class="scenes__grid">
        <button
          v-for="scene in group.scenes"
          :key="scene.id"
          type="button"
          class="scenes__item"
          :class="{ 'scenes__item--light': light(scene.colors) }"
          :style="{ background: background(scene.colors) }"
          :disabled="!editable || busyId !== null"
          :aria-busy="busyId === scene.id"
          :data-testid="`scene-${scene.id}`"
          @click="emit('activate', scene.id)"
        >
          <span class="scenes__name">{{ scene.name }}</span>
          <VendorBadge v-if="showVendor" :vendor="scene.vendor" short class="scenes__vendor" />
          <span v-if="busyId === scene.id" class="scenes__busy mdi mdi-loading mdi-spin" aria-hidden="true" />
        </button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.scenes {
  display: flex;
  flex-direction: column;
  gap: 12px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.scenes__empty {
  opacity: 0.6;
}
.scenes__room {
  margin: 0 0 6px;
  font-size: 0.8125rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  opacity: 0.7;
}
.scenes__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
  gap: 8px;
}
.scenes__item {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: flex-end;
  gap: 4px;
  min-height: 72px;
  padding: 10px;
  border: none;
  border-radius: 10px;
  color: #fff;
  font: inherit;
  text-align: left;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.55);
  cursor: pointer;
}
.scenes__item--light {
  color: rgba(0, 0, 0, 0.87);
  text-shadow: none;
  box-shadow: inset 0 0 0 1px rgba(0, 0, 0, 0.12);
}
.scenes__item:disabled {
  cursor: default;
}
.scenes__item:not(:disabled):hover {
  filter: brightness(1.08);
}
.scenes__item:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 2px;
}
.scenes__name {
  font-weight: 600;
}
.scenes__vendor {
  background: rgba(255, 255, 255, 0.85);
  text-shadow: none;
}
.scenes__busy {
  position: absolute;
  top: 8px;
  right: 8px;
  font-size: 18px;
}
</style>
