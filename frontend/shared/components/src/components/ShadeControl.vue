<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { clamp } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** 0 = closed, 100 = open */
    level?: number | null
    editable?: boolean
    width?: number
    labels?: Partial<Record<'open' | 'close' | 'position', string>>
  }>(),
  { level: 0, editable: false, width: 120, labels: () => ({}) },
)
const emit = defineEmits<{ 'update:level': [value: number] }>()

const t = computed(() => ({ open: 'Open', close: 'Close', position: 'Position', ...props.labels }))
const value = ref(clamp(props.level ?? 0, 0, 100))
watch(
  () => props.level,
  (v) => (value.value = clamp(v ?? 0, 0, 100)),
)
// Shade height in the window graphic: closed = full height
const shade = computed(() => 100 - value.value)
const slats = computed(() => Math.max(0, Math.floor(shade.value / 8)))
</script>

<template>
  <div class="shade">
    <svg viewBox="0 0 100 110" :width="width" :height="(width * 110) / 100" role="img" :aria-label="`${t.position} ${Math.round(value)} %`">
      <rect x="5" y="8" width="90" height="98" rx="2" class="shade__window" />
      <line x1="50" y1="8" x2="50" y2="106" class="shade__frame" />
      <rect x="5" y="8" width="90" :height="(shade / 100) * 98" class="shade__blind" data-testid="shade-blind" />
      <line v-for="i in slats" :key="i" x1="5" x2="95" :y1="8 + i * 7.84" :y2="8 + i * 7.84" class="shade__slat" />
      <rect x="2" y="2" width="96" height="8" rx="2" class="shade__box" />
    </svg>
    <div class="shade__value">{{ Math.round(value) }} %</div>
    <div v-if="editable" class="shade__controls">
      <button type="button" class="shade__btn" :aria-label="t.close" data-testid="shade-close" @click="emit('update:level', 0)">
        <span class="mdi mdi-arrow-collapse-down" />
      </button>
      <input
        v-model.number="value"
        type="range"
        min="0"
        max="100"
        step="5"
        class="shade__range"
        :aria-label="t.position"
        data-testid="shade-range"
        @change="emit('update:level', value)"
      />
      <button type="button" class="shade__btn" :aria-label="t.open" data-testid="shade-open" @click="emit('update:level', 100)">
        <span class="mdi mdi-arrow-collapse-up" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.shade {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.shade__window {
  fill: rgba(var(--v-theme-info, 33, 150, 243), 0.15);
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.4);
  stroke-width: 2;
}
.shade__frame {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  stroke-width: 1.5;
}
.shade__blind {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  transition: height 0.4s;
}
.shade__slat {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  stroke-width: 1;
}
.shade__box {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.5);
}
.shade__value {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.shade__controls {
  display: flex;
  align-items: center;
  gap: 6px;
}
.shade__range {
  width: 120px;
}
.shade__btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  background: transparent;
  color: inherit;
  cursor: pointer;
}
</style>
