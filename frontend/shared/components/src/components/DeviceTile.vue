<script setup lang="ts">
import { computed } from 'vue'
import type { SmartDeviceData } from '../types'
import { formatNumber } from '../utils/math'
import { KIND_ICONS, kelvinToHex } from '../utils/smarthome'
import BatteryIndicator from './BatteryIndicator.vue'
import VendorBadge from './VendorBadge.vue'

const props = withDefaults(
  defineProps<{
    device: SmartDeviceData
    editable?: boolean
    showRoom?: boolean
    showVendor?: boolean
    locale?: string
    labels?: Partial<
      Record<
        'on' | 'off' | 'offline' | 'motion' | 'noMotion' | 'open' | 'closed' | 'locked' | 'unlocked' | 'jammed' | 'toggle',
        string
      >
    >
  }>(),
  { editable: false, showRoom: true, showVendor: true, locale: undefined, labels: () => ({}) },
)
const emit = defineEmits<{ toggle: [on: boolean]; open: [] }>()

const t = computed(() => ({
  on: 'On',
  off: 'Off',
  offline: 'Offline',
  motion: 'Motion',
  noMotion: 'No motion',
  open: 'Open',
  closed: 'Closed',
  locked: 'Locked',
  unlocked: 'Unlocked',
  jammed: 'Jammed',
  toggle: 'Switch',
  ...props.labels,
}))
const s = computed(() => props.device.state)
const switchable = computed(() => props.device.capabilities.includes('on'))
const lit = computed(() => switchable.value && !!s.value.on)
const glow = computed(() => {
  if (!lit.value || props.device.kind !== 'light') return null
  return s.value.color ?? kelvinToHex(s.value.colorTemp ?? 2700)
})
const n = (v: number, d = 1) => formatNumber(v, d, props.locale)

/** Main line: the most relevant value for the kind of device */
const summary = computed(() => {
  const st = s.value
  if (!props.device.online) return t.value.offline
  const parts: string[] = []
  if (switchable.value) parts.push(st.on ? (st.brightness != null ? `${n(st.brightness, 0)} %` : t.value.on) : t.value.off)
  if (st.power != null && st.on) parts.push(`${n(st.power, 0)} W`)
  if (props.device.kind === 'thermostat') {
    const target = st.heatSetpoint != null && st.thermostatMode !== 'off' ? ` → ${n(st.heatSetpoint)} °C` : ''
    if (st.temperature != null) parts.push(`${n(st.temperature)} °C${target}`)
  } else if (st.temperature != null) parts.push(`${n(st.temperature)} °C`)
  if (st.humidity != null) parts.push(`${n(st.humidity, 0)} %rF`)
  if (st.motion != null) parts.push(st.motion ? t.value.motion : t.value.noMotion)
  if (st.contact) parts.push(t.value[st.contact])
  if (st.lock && st.lock !== 'unknown') parts.push(t.value[st.lock])
  if (st.shadeLevel != null) parts.push(`${n(st.shadeLevel, 0)} %`)
  return parts.join(' · ') || '–'
})
const alert = computed(() => s.value.lock === 'jammed' || s.value.lock === 'unlocked' || s.value.motion === true || s.value.contact === 'open')
</script>

<template>
  <article
    class="dtile"
    :class="{ 'dtile--lit': lit, 'dtile--offline': !device.online, 'dtile--alert': alert }"
    :style="glow ? { '--glow': glow } : undefined"
    :data-testid="`device-${device.id}`"
  >
    <button type="button" class="dtile__main" :aria-label="device.name" @click="emit('open')">
      <span class="dtile__icon mdi" :class="KIND_ICONS[device.kind]" aria-hidden="true" />
      <span class="dtile__text">
        <span class="dtile__name">{{ device.name }}</span>
        <span class="dtile__summary" data-testid="device-summary">{{ summary }}</span>
        <span class="dtile__meta">
          <span v-if="showRoom && device.room">{{ device.room }}</span>
          <VendorBadge v-if="showVendor" :vendor="device.vendor" short />
          <BatteryIndicator v-if="device.state.battery != null" :level="device.state.battery" />
        </span>
      </span>
    </button>
    <button
      v-if="switchable && editable"
      type="button"
      role="switch"
      class="dtile__toggle"
      :aria-checked="lit"
      :aria-label="`${t.toggle} ${device.name}`"
      :disabled="!device.online"
      :data-testid="`toggle-${device.id}`"
      @click="emit('toggle', !lit)"
    >
      <span class="mdi mdi-power" />
    </button>
  </article>
</template>

<style scoped>
.dtile {
  position: relative;
  display: flex;
  align-items: stretch;
  min-width: 0;
  border-radius: 10px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.12);
  background: rgb(var(--v-theme-surface, 255, 255, 255));
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  transition: box-shadow 0.2s, border-color 0.2s;
}
.dtile--lit {
  border-color: color-mix(in srgb, var(--glow, #ffd27a) 70%, transparent);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--glow, #ffd27a) 50%, transparent);
}
.dtile--offline {
  opacity: 0.55;
}
.dtile--alert {
  border-color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.dtile__main {
  display: flex;
  flex: 1;
  min-width: 0;
  gap: 10px;
  padding: 10px 12px;
  border: none;
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
  border-radius: 10px;
}
.dtile__main:focus-visible,
.dtile__toggle:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: -2px;
}
.dtile__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  font-size: 22px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.dtile--lit .dtile__icon {
  background: var(--glow, #ffd27a);
  color: rgba(0, 0, 0, 0.7);
}
.dtile__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  gap: 1px;
}
.dtile__name {
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.dtile__summary {
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
  opacity: 0.8;
}
.dtile__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 2px 8px;
  font-size: 0.75rem;
  opacity: 0.75;
}
.dtile__toggle {
  flex-shrink: 0;
  width: 48px;
  border: none;
  border-left: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.08);
  border-radius: 0 10px 10px 0;
  background: transparent;
  color: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.5);
  font-size: 22px;
  cursor: pointer;
}
.dtile__toggle[aria-checked='true'] {
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.dtile__toggle:disabled {
  cursor: default;
}
</style>
