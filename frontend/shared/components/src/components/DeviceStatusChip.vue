<script setup lang="ts">
import { computed } from 'vue'
import type { DeviceStatusName } from '../types'

const props = withDefaults(
  defineProps<{
    status: DeviceStatusName
    labels?: Partial<Record<DeviceStatusName, string>>
    size?: 'small' | 'default'
  }>(),
  { labels: () => ({}), size: 'small' },
)

const t = computed(() => ({
  online: 'Online',
  offline: 'Offline',
  disabled: 'Disabled',
  updating: 'Updating',
  restarting: 'Restarting',
  ...props.labels,
}))
</script>

<template>
  <span class="dchip" :class="[`dchip--${status}`, `dchip--${size}`]" :data-testid="`status-${status}`">
    <span class="dchip__dot" aria-hidden="true" />{{ t[status] }}
  </span>
</template>

<style scoped>
.dchip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 1px 8px;
  font-size: 0.75rem;
  line-height: 1.6;
  white-space: nowrap;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 10px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.dchip--default {
  padding: 2px 10px;
  font-size: 0.8125rem;
}
.dchip__dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}
.dchip--online .dchip__dot {
  background: rgb(var(--v-theme-success, 76, 175, 80));
}
.dchip--offline .dchip__dot {
  background: rgb(var(--v-theme-error, 176, 0, 32));
}
.dchip--disabled .dchip__dot {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
}
.dchip--updating .dchip__dot,
.dchip--restarting .dchip__dot {
  background: rgb(var(--v-theme-info, 33, 150, 243));
}
@media (prefers-reduced-motion: no-preference) {
  .dchip--updating .dchip__dot,
  .dchip--restarting .dchip__dot {
    animation: dchip-pulse 1.2s ease-in-out infinite;
  }
}
@keyframes dchip-pulse {
  50% {
    opacity: 0.3;
  }
}
</style>
