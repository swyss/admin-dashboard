<script setup lang="ts">
import { computed } from 'vue'
import type { WeatherConditionName } from '../types'
import { weatherIconName } from '../utils/weather'

const props = withDefaults(
  defineProps<{
    condition: WeatherConditionName | null | undefined
    size?: number
    label?: string
  }>(),
  { size: 48, label: undefined },
)

const icon = computed(() => weatherIconName(props.condition))
</script>

<template>
  <span
    class="wicon mdi"
    :class="icon"
    role="img"
    :aria-label="label ?? condition ?? 'unknown'"
    :style="{ fontSize: `${size}px` }"
  />
</template>

<style scoped>
.wicon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 1;
  color: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.75);
}
</style>
