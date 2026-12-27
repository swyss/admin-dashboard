<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'

interface Candidate {
  id: string
  host: string
}

const props = withDefaults(
  defineProps<{
    candidates?: Candidate[]
    busy?: boolean
    discovering?: boolean
    error?: string | null
    paired?: boolean
    /** Seconds the bridge accepts pairing after the link button was pressed */
    window?: number
    labels?: Partial<
      Record<'step1' | 'step2' | 'step3' | 'host' | 'discover' | 'pressed' | 'pair' | 'remaining' | 'paired' | 'hostHint', string>
    >
  }>(),
  { candidates: () => [], busy: false, discovering: false, error: null, paired: false, window: 30, labels: () => ({}) },
)
const emit = defineEmits<{ discover: []; pair: [host: string] }>()

const t = computed(() => ({
  step1: 'Find the bridge',
  step2: 'Press the round link button on the bridge',
  step3: 'Connect within 30 seconds',
  host: 'IP address or host name',
  hostHint: 'e.g. 192.168.1.20',
  discover: 'Search',
  pressed: 'Button pressed',
  pair: 'Connect',
  remaining: 's left',
  paired: 'Bridge connected',
  ...props.labels,
}))
const host = ref('')
const countdown = ref(0)
let timer: ReturnType<typeof setInterval> | undefined
const validHost = computed(() => /^[A-Za-z0-9.-]{1,253}$/.test(host.value.trim()))
const step = computed(() => (props.paired ? 4 : countdown.value > 0 ? 3 : validHost.value ? 2 : 1))

watch(
  () => props.candidates,
  (list) => {
    if (!host.value && list.length === 1 && list[0]) host.value = list[0].host
  },
)

function pressed(): void {
  clearInterval(timer)
  countdown.value = props.window
  timer = setInterval(() => {
    countdown.value = Math.max(0, countdown.value - 1)
    if (countdown.value === 0) clearInterval(timer)
  }, 1000)
}
function pair(): void {
  if (validHost.value) emit('pair', host.value.trim())
}
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <div class="pairing" data-testid="bridge-pairing">
    <div v-if="paired" class="pairing__done"><span class="mdi mdi-check-circle" /> {{ t.paired }}</div>
    <ol v-else class="pairing__steps">
      <li :class="{ 'pairing__step--active': step === 1, 'pairing__step--done': step > 1 }">
        <span class="pairing__num">1</span>
        <div class="pairing__body">
          <div class="pairing__title">{{ t.step1 }}</div>
          <div class="pairing__row">
            <input v-model="host" class="pairing__input" :placeholder="t.hostHint" :aria-label="t.host" autocomplete="off" data-testid="pairing-host" />
            <button type="button" class="pairing__btn" :disabled="discovering" data-testid="pairing-discover" @click="emit('discover')">
              <span class="mdi" :class="discovering ? 'mdi-loading mdi-spin' : 'mdi-magnify'" /> {{ t.discover }}
            </button>
          </div>
          <div v-if="candidates.length" class="pairing__candidates">
            <button v-for="c in candidates" :key="c.id + c.host" type="button" class="pairing__chip" @click="host = c.host">
              {{ c.host }} <small>{{ c.id }}</small>
            </button>
          </div>
        </div>
      </li>
      <li :class="{ 'pairing__step--active': step === 2, 'pairing__step--done': step > 2 }">
        <span class="pairing__num">2</span>
        <div class="pairing__body">
          <div class="pairing__title">{{ t.step2 }}</div>
          <button type="button" class="pairing__btn" :disabled="!validHost" data-testid="pairing-pressed" @click="pressed">{{ t.pressed }}</button>
        </div>
      </li>
      <li :class="{ 'pairing__step--active': step === 3 }">
        <span class="pairing__num">3</span>
        <div class="pairing__body">
          <div class="pairing__title">{{ t.step3 }}</div>
          <div class="pairing__row">
            <button
              type="button"
              class="pairing__btn pairing__btn--primary"
              :disabled="!validHost || busy"
              data-testid="pairing-connect"
              @click="pair"
            >
              <span v-if="busy" class="mdi mdi-loading mdi-spin" /> {{ t.pair }}
            </button>
            <span v-if="countdown > 0" class="pairing__countdown" data-testid="pairing-countdown">{{ countdown }} {{ t.remaining }}</span>
          </div>
        </div>
      </li>
    </ol>
    <div v-if="error" class="pairing__error" role="alert">{{ error }}</div>
  </div>
</template>

<style scoped>
.pairing {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.875rem;
}
.pairing__steps {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.pairing__steps li {
  display: flex;
  gap: 10px;
  opacity: 0.55;
}
.pairing__steps li.pairing__step--active,
.pairing__steps li.pairing__step--done {
  opacity: 1;
}
.pairing__num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  border: 2px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
  font-weight: 600;
  font-size: 0.8125rem;
}
.pairing__step--active .pairing__num {
  border-color: rgb(var(--v-theme-primary, 25, 118, 210));
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.pairing__step--done .pairing__num {
  background: rgb(var(--v-theme-success, 76, 175, 80));
  border-color: rgb(var(--v-theme-success, 76, 175, 80));
  color: #fff;
}
.pairing__body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
  min-width: 0;
}
.pairing__title {
  font-weight: 500;
}
.pairing__row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.pairing__input {
  flex: 1;
  min-width: 160px;
  padding: 6px 10px;
  border-radius: 6px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
  background: transparent;
  color: inherit;
  font: inherit;
}
.pairing__btn {
  padding: 6px 12px;
  border-radius: 6px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: pointer;
  align-self: flex-start;
}
.pairing__btn:disabled {
  opacity: 0.5;
  cursor: default;
}
.pairing__btn--primary {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
  border-color: rgb(var(--v-theme-primary, 25, 118, 210));
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
}
.pairing__input:focus-visible,
.pairing__btn:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 1px;
}
.pairing__candidates {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.pairing__chip {
  padding: 2px 8px;
  border-radius: 999px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  background: transparent;
  color: inherit;
  font: inherit;
  font-size: 0.75rem;
  cursor: pointer;
}
.pairing__countdown {
  font-variant-numeric: tabular-nums;
  color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.pairing__done {
  color: rgb(var(--v-theme-success, 76, 175, 80));
  font-weight: 600;
}
.pairing__error {
  margin-top: 10px;
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
</style>
