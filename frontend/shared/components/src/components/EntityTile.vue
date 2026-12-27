<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    name: string
    /** On/off state (v-model) */
    modelValue?: boolean
    /** Material Design icon, e.g. mdi-lightbulb */
    icon?: string
    /** Brightness 0-100 for dimmable lights (v-model:brightness); null hides the slider */
    brightness?: number | null
    /** Secondary text, e.g. a room or a sensor value */
    subtitle?: string
    unavailable?: boolean
    readonly?: boolean
    labels?: Partial<{ on: string; off: string; unavailable: string }>
  }>(),
  {
    modelValue: false,
    icon: 'mdi-lightbulb',
    brightness: null,
    subtitle: '',
    unavailable: false,
    readonly: false,
    labels: () => ({}),
  },
)

const emit = defineEmits<{ 'update:modelValue': [value: boolean]; 'update:brightness': [value: number] }>()

const t = computed(() => ({ on: 'On', off: 'Off', unavailable: 'Unavailable', ...props.labels }))
const interactive = computed(() => !props.unavailable && !props.readonly)
const stateText = computed(() => {
  if (props.unavailable) return t.value.unavailable
  if (props.modelValue && props.brightness !== null) return `${t.value.on} · ${Math.round(props.brightness)} %`
  return props.modelValue ? t.value.on : t.value.off
})

function toggle(): void {
  if (interactive.value) emit('update:modelValue', !props.modelValue)
}
</script>

<template>
  <div class="entity" :class="{ 'entity--on': modelValue && !unavailable, 'entity--unavailable': unavailable }">
    <button
      type="button"
      class="entity__toggle"
      role="switch"
      :aria-checked="modelValue"
      :aria-label="name"
      :disabled="!interactive"
      data-testid="entity-toggle"
      @click="toggle"
    >
      <span class="entity__icon mdi" :class="icon" aria-hidden="true" />
      <span class="entity__text">
        <span class="entity__name">{{ name }}</span>
        <span class="entity__state">{{ subtitle ? `${subtitle} · ` : '' }}{{ stateText }}</span>
      </span>
    </button>
    <v-slider
      v-if="brightness !== null && modelValue && !unavailable"
      :model-value="brightness"
      min="1"
      max="100"
      step="1"
      density="compact"
      hide-details
      color="primary"
      :disabled="readonly"
      :aria-label="`${name} brightness`"
      class="entity__slider"
      @update:model-value="emit('update:brightness', $event)"
    />
  </div>
</template>

<style scoped>
.entity {
  display: flex;
  flex-direction: column;
  min-width: 180px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
  border-radius: 4px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.entity--on {
  border-color: rgba(var(--v-theme-primary, 25, 118, 210), 0.5);
}
.entity--unavailable {
  opacity: 0.55;
}
.entity__toggle {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 10px 12px;
  border: none;
  background: none;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
}
.entity__toggle:disabled {
  cursor: default;
}
.entity__toggle:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: -2px;
}
.entity__icon {
  font-size: 24px;
  line-height: 1;
  opacity: 0.45;
}
.entity--on .entity__icon {
  color: rgb(var(--v-theme-primary, 25, 118, 210));
  opacity: 1;
}
.entity__text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.entity__name {
  font-weight: 500;
  font-size: 0.875rem;
}
.entity__state {
  font-size: 0.75rem;
  opacity: 0.6;
}
.entity__slider {
  padding: 0 12px 6px;
}
</style>
