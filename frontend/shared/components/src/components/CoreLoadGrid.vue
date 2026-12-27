<script setup lang="ts">
import { computed } from 'vue'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Load per logical core in percent */
    cores: readonly number[]
    warnAt?: number
    errorAt?: number
    locale?: string
    coreLabel?: string
  }>(),
  { warnAt: 70, errorAt: 90, locale: undefined, coreLabel: 'Core' },
)

const average = computed(() => (props.cores.length ? props.cores.reduce((a, b) => a + b, 0) / props.cores.length : 0))
const tone = (v: number) => (v >= props.errorAt ? 'error' : v >= props.warnAt ? 'warning' : 'ok')
</script>

<template>
  <div class="cores" role="img" :aria-label="`${cores.length} cores, average ${formatNumber(average, 0, locale)} %`">
    <div v-for="(v, i) in cores" :key="i" class="cores__cell" :title="`${coreLabel} ${i}: ${formatNumber(v, 1, locale)} %`">
      <div class="cores__bar">
        <span :class="`cores__fill--${tone(v)}`" :style="{ height: `${Math.min(100, Math.max(0, v))}%` }" />
      </div>
      <span class="cores__label">{{ i }}</span>
    </div>
  </div>
</template>

<style scoped>
.cores {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(22px, 1fr));
  gap: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.cores__cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}
.cores__bar {
  position: relative;
  width: 100%;
  height: 48px;
  overflow: hidden;
  border-radius: 2px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.07);
}
.cores__bar span {
  position: absolute;
  right: 0;
  bottom: 0;
  left: 0;
}
.cores__fill--ok {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
}
.cores__fill--warning {
  background: rgb(var(--v-theme-warning, 251, 140, 0));
}
.cores__fill--error {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.cores__label {
  font-size: 0.625rem;
  opacity: 0.55;
}
</style>
