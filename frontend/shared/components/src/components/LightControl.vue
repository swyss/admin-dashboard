<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { SmartCommandEvent, SmartCommandType, SmartDeviceStateData } from '../types'
import { kelvinToHex } from '../utils/smarthome'
import ColorWheel from './ColorWheel.vue'

const props = withDefaults(
  defineProps<{
    state: SmartDeviceStateData
    capabilities: SmartCommandType[]
    disabled?: boolean
    /** Quick colours below the wheel */
    swatches?: string[]
    labels?: Partial<Record<'power' | 'brightness' | 'colorTemp' | 'color' | 'on' | 'off', string>>
  }>(),
  {
    disabled: false,
    swatches: () => ['#ff3b30', '#ff9500', '#ffcc00', '#34c759', '#00c7be', '#007aff', '#5856d6', '#ff2d55'],
    labels: () => ({}),
  },
)
const emit = defineEmits<{ command: [command: SmartCommandEvent] }>()

const t = computed(() => ({
  power: 'Power',
  brightness: 'Brightness',
  colorTemp: 'White',
  color: 'Colour',
  on: 'On',
  off: 'Off',
  ...props.labels,
}))
const can = (type: SmartCommandType) => props.capabilities.includes(type)
const kMin = computed(() => props.state.colorTempMin ?? 2000)
const kMax = computed(() => props.state.colorTempMax ?? 6500)

// Local slider values follow the device but stay put while the user drags
const brightness = ref(props.state.brightness ?? 0)
const kelvin = ref(props.state.colorTemp ?? Math.round((kMin.value + kMax.value) / 2))
watch(
  () => props.state.brightness,
  (v) => (brightness.value = v ?? 0),
)
watch(
  () => props.state.colorTemp,
  (v) => {
    if (v) kelvin.value = v
  },
)
const preview = computed(() => {
  if (!props.state.on) return 'transparent'
  return props.state.color ?? kelvinToHex(props.state.colorTemp ?? 2700)
})
const kelvinTrack = computed(
  () => `linear-gradient(to right, ${kelvinToHex(kMin.value)}, ${kelvinToHex((kMin.value + kMax.value) / 2)}, ${kelvinToHex(kMax.value)})`,
)

function send(type: SmartCommandType, value?: number | string): void {
  if (!props.disabled) emit('command', value === undefined ? { type } : { type, value })
}
</script>

<template>
  <div class="lightctl" :class="{ 'lightctl--off': !state.on, 'lightctl--disabled': disabled }">
    <div class="lightctl__head">
      <span class="lightctl__bulb" :style="{ '--glow': preview }" aria-hidden="true"><span class="mdi mdi-lightbulb" /></span>
      <span class="lightctl__title">{{ t.power }}</span>
      <button
        v-if="can('on')"
        type="button"
        role="switch"
        :aria-checked="!!state.on"
        :disabled="disabled"
        class="lightctl__switch"
        data-testid="light-power"
        @click="send(state.on ? 'off' : 'on')"
      >
        <span class="lightctl__knob" />
        <span class="lightctl__sr">{{ state.on ? t.on : t.off }}</span>
      </button>
    </div>

    <label v-if="can('brightness')" class="lightctl__row">
      <span class="lightctl__label">{{ t.brightness }} <b>{{ Math.round(brightness) }} %</b></span>
      <input
        v-model.number="brightness"
        type="range"
        min="0"
        max="100"
        step="1"
        :disabled="disabled"
        class="lightctl__range lightctl__range--brightness"
        data-testid="light-brightness"
        @change="send('brightness', brightness)"
      />
    </label>

    <label v-if="can('color_temp')" class="lightctl__row">
      <span class="lightctl__label">{{ t.colorTemp }} <b>{{ kelvin }} K</b></span>
      <input
        v-model.number="kelvin"
        type="range"
        :min="kMin"
        :max="kMax"
        step="50"
        :disabled="disabled"
        class="lightctl__range"
        :style="{ '--track': kelvinTrack }"
        data-testid="light-kelvin"
        @change="send('color_temp', kelvin)"
      />
    </label>

    <div v-if="can('color')" class="lightctl__color">
      <span class="lightctl__label">{{ t.color }}</span>
      <div class="lightctl__colorbody">
        <ColorWheel :model-value="state.color" :size="150" :disabled="disabled" :label="t.color" @update:model-value="(v: string) => send('color', v)" />
        <div class="lightctl__swatches">
          <button
            v-for="c in swatches"
            :key="c"
            type="button"
            class="lightctl__swatch"
            :class="{ 'lightctl__swatch--on': state.color?.toLowerCase() === c.toLowerCase() }"
            :style="{ background: c }"
            :aria-label="c"
            :disabled="disabled"
            :data-testid="`swatch-${c.slice(1)}`"
            @click="send('color', c)"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.lightctl {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 260px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.875rem;
}
.lightctl--disabled {
  opacity: 0.6;
}
.lightctl__head {
  display: flex;
  align-items: center;
  gap: 10px;
}
.lightctl__bulb {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  font-size: 20px;
  background: var(--glow);
  box-shadow: 0 0 16px var(--glow);
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.15);
  color: rgba(0, 0, 0, 0.55);
}
.lightctl--off .lightctl__bulb {
  box-shadow: none;
  color: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.4);
}
.lightctl__title {
  flex: 1;
  font-weight: 500;
}
.lightctl__switch {
  position: relative;
  width: 46px;
  height: 26px;
  border-radius: 13px;
  border: none;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  cursor: pointer;
  transition: background 0.2s;
}
.lightctl__switch[aria-checked='true'] {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
}
.lightctl__switch:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 2px;
}
.lightctl__knob {
  position: absolute;
  top: 3px;
  left: 3px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #fff;
  transition: transform 0.2s;
}
.lightctl__switch[aria-checked='true'] .lightctl__knob {
  transform: translateX(20px);
}
.lightctl__sr {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
}
.lightctl__row {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.lightctl__label {
  display: flex;
  justify-content: space-between;
  opacity: 0.8;
}
.lightctl__label b {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.lightctl__range {
  width: 100%;
  height: 10px;
  border-radius: 5px;
  appearance: none;
  background: var(--track, rgba(var(--v-theme-on-surface, 0, 0, 0), 0.15));
  cursor: pointer;
}
.lightctl__range--brightness {
  --track: linear-gradient(to right, #333, #fff6d5);
}
.lightctl__range::-webkit-slider-thumb {
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #fff;
  border: 2px solid rgba(0, 0, 0, 0.4);
}
.lightctl__range::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #fff;
  border: 2px solid rgba(0, 0, 0, 0.4);
}
.lightctl__color {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.lightctl__colorbody {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16px;
}
.lightctl__swatches {
  display: grid;
  grid-template-columns: repeat(4, 28px);
  gap: 8px;
}
.lightctl__swatch {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 2px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.15);
  cursor: pointer;
}
.lightctl__swatch--on {
  border-color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.lightctl__swatch:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 2px;
}
</style>
