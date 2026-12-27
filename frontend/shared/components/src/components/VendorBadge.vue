<script setup lang="ts">
import { computed } from 'vue'
import type { SmartVendor } from '../types'
import { VENDOR_NAMES } from '../utils/smarthome'

const props = withDefaults(defineProps<{ vendor: SmartVendor; size?: 'small' | 'default'; short?: boolean }>(), {
  size: 'small',
  short: false,
})
const SHORT: Record<SmartVendor, string> = { hue: 'Hue', smartthings: 'ST', google: 'Nest', demo: 'Demo' }
const label = computed(() => (props.short ? SHORT[props.vendor] : VENDOR_NAMES[props.vendor]))
</script>

<template>
  <span class="vbadge" :class="[`vbadge--${vendor}`, `vbadge--${size}`]" :title="VENDOR_NAMES[vendor]" data-testid="vendor-badge">
    <span class="vbadge__dot" aria-hidden="true" />{{ label }}
  </span>
</template>

<style scoped>
.vbadge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0 6px;
  border-radius: 999px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.2);
  font-size: 0.6875rem;
  line-height: 18px;
  white-space: nowrap;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --vb: #7a7a7a;
}
.vbadge--default {
  font-size: 0.8125rem;
  line-height: 22px;
  padding: 0 8px;
}
.vbadge__dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--vb);
}
/* Neutral identification colours, not brand colours */
.vbadge--hue {
  --vb: #e6a23c;
}
.vbadge--smartthings {
  --vb: #3b82f6;
}
.vbadge--google {
  --vb: #22a06b;
}
.vbadge--demo {
  --vb: #9e9e9e;
}
</style>
