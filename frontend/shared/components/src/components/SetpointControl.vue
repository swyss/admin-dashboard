<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { formatNumber, snapToStep } from '../utils/math'

const props = withDefaults(
  defineProps<{
    /** Active setpoint (written value) */
    modelValue: number
    /** Measured process value */
    actual?: number | null
    min?: number
    max?: number
    step?: number
    unit?: string
    decimals?: number
    label?: string
    disabled?: boolean
    /** Changes must be confirmed with "Apply" before they are emitted */
    confirm?: boolean
    locale?: string
    labels?: Partial<{ setpoint: string; actual: string; deviation: string; apply: string; cancel: string }>
  }>(),
  {
    actual: null,
    min: 0,
    max: 100,
    step: 1,
    unit: '',
    decimals: 1,
    label: '',
    disabled: false,
    confirm: true,
    locale: undefined,
    labels: () => ({}),
  },
)

const emit = defineEmits<{ 'update:modelValue': [value: number] }>()

const t = computed(() => ({
  setpoint: 'Setpoint',
  actual: 'Actual',
  deviation: 'Deviation',
  apply: 'Apply',
  cancel: 'Cancel',
  ...props.labels,
}))

const draft = ref(props.modelValue)
watch(
  () => props.modelValue,
  (v) => (draft.value = v),
)
const pending = computed(() => draft.value !== props.modelValue)

function set(value: number): void {
  draft.value = snapToStep(value, props.min, props.max, props.step)
  if (!props.confirm) apply()
}
function apply(): void {
  if (draft.value !== props.modelValue) emit('update:modelValue', draft.value)
}
function cancel(): void {
  draft.value = props.modelValue
}
function onInput(event: Event): void {
  const value = Number.parseFloat((event.target as HTMLInputElement).value.replace(',', '.'))
  if (Number.isFinite(value)) set(value)
}

const fmt = (v: number) => formatNumber(v, props.decimals, props.locale)
const deviation = computed(() => (props.actual === null ? null : props.actual - props.modelValue))
</script>

<template>
  <div class="setpoint" :class="{ 'setpoint--disabled': disabled }" role="group" :aria-label="label || t.setpoint">
    <div v-if="label" class="setpoint__label">{{ label }}</div>
    <dl class="setpoint__values">
      <div>
        <dt>{{ t.actual }}</dt>
        <dd data-testid="setpoint-actual">{{ actual === null ? '–' : `${fmt(actual)} ${unit}`.trim() }}</dd>
      </div>
      <div>
        <dt>{{ t.setpoint }}</dt>
        <dd>{{ `${fmt(modelValue)} ${unit}`.trim() }}</dd>
      </div>
      <div v-if="deviation !== null">
        <dt>{{ t.deviation }}</dt>
        <dd>{{ `${deviation >= 0 ? '+' : ''}${fmt(deviation)} ${unit}`.trim() }}</dd>
      </div>
    </dl>
    <div class="setpoint__editor">
      <v-btn
        icon="mdi-minus"
        size="small"
        variant="outlined"
        :disabled="disabled || draft <= min"
        :aria-label="`${t.setpoint} -${step}`"
        @click="set(draft - step)"
      />
      <input
        class="setpoint__input"
        type="text"
        inputmode="decimal"
        :value="fmt(draft)"
        :disabled="disabled"
        :aria-label="t.setpoint"
        data-testid="setpoint-input"
        @change="onInput"
      />
      <span class="setpoint__unit">{{ unit }}</span>
      <v-btn
        icon="mdi-plus"
        size="small"
        variant="outlined"
        :disabled="disabled || draft >= max"
        :aria-label="`${t.setpoint} +${step}`"
        @click="set(draft + step)"
      />
    </div>
    <div v-if="confirm && pending" class="setpoint__actions">
      <v-btn size="small" color="primary" variant="flat" data-testid="setpoint-apply" @click="apply">{{ t.apply }}</v-btn>
      <v-btn size="small" variant="text" @click="cancel">{{ t.cancel }}</v-btn>
    </div>
  </div>
</template>

<style scoped>
.setpoint {
  display: inline-flex;
  flex-direction: column;
  gap: 8px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.setpoint--disabled {
  opacity: 0.55;
}
.setpoint__label {
  font-weight: 600;
  font-size: 0.875rem;
}
.setpoint__values {
  display: flex;
  gap: 20px;
  margin: 0;
}
.setpoint__values dt {
  font-size: 0.75rem;
  opacity: 0.6;
}
.setpoint__values dd {
  margin: 0;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.setpoint__editor {
  display: flex;
  align-items: center;
  gap: 8px;
}
.setpoint__input {
  width: 80px;
  height: 36px;
  padding: 0 8px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
  border-radius: 4px;
  color: inherit;
  background: transparent;
  font: inherit;
  font-size: 1rem;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.setpoint__input:focus {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: -1px;
}
.setpoint__unit {
  min-width: 24px;
  font-size: 0.875rem;
  opacity: 0.6;
}
.setpoint__actions {
  display: flex;
  gap: 8px;
}
</style>
