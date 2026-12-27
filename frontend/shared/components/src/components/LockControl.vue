<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'

const props = withDefaults(
  defineProps<{
    state?: 'locked' | 'unlocked' | 'jammed' | 'unknown' | null
    editable?: boolean
    /** Unlocking is a separate permission (administrators) */
    canUnlock?: boolean
    /** Seconds the confirmation of "unlock" stays armed */
    confirmSeconds?: number
    labels?: Partial<Record<'locked' | 'unlocked' | 'jammed' | 'unknown' | 'lock' | 'unlock' | 'confirm', string>>
  }>(),
  { state: 'unknown', editable: false, canUnlock: false, confirmSeconds: 5, labels: () => ({}) },
)
const emit = defineEmits<{ lock: []; unlock: [] }>()

const t = computed(() => ({
  locked: 'Locked',
  unlocked: 'Unlocked',
  jammed: 'Jammed',
  unknown: 'Unknown',
  lock: 'Lock',
  unlock: 'Unlock',
  confirm: 'Really unlock?',
  ...props.labels,
}))
const current = computed(() => props.state ?? 'unknown')
const armed = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined

function unlock(): void {
  if (!armed.value) {
    armed.value = true
    timer = setTimeout(() => (armed.value = false), props.confirmSeconds * 1000)
    return
  }
  clearTimeout(timer)
  armed.value = false
  emit('unlock')
}
onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <div class="lockctl" :class="`lockctl--${current}`">
    <span class="lockctl__icon mdi" :class="current === 'unlocked' ? 'mdi-lock-open-variant-outline' : current === 'jammed' ? 'mdi-lock-alert-outline' : 'mdi-lock-outline'" aria-hidden="true" />
    <span class="lockctl__state" data-testid="lock-state">{{ t[current] }}</span>
    <div v-if="editable" class="lockctl__actions">
      <button v-if="current !== 'locked'" type="button" class="lockctl__btn" data-testid="lock-lock" @click="emit('lock')">
        {{ t.lock }}
      </button>
      <button
        v-if="canUnlock && current !== 'unlocked'"
        type="button"
        class="lockctl__btn lockctl__btn--danger"
        :class="{ 'lockctl__btn--armed': armed }"
        data-testid="lock-unlock"
        @click="unlock"
      >
        {{ armed ? t.confirm : t.unlock }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.lockctl {
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  --lock: rgb(var(--v-theme-success, 76, 175, 80));
}
.lockctl--unlocked {
  --lock: rgb(var(--v-theme-warning, 251, 140, 0));
}
.lockctl--jammed {
  --lock: rgb(var(--v-theme-error, 176, 0, 32));
}
.lockctl--unknown {
  --lock: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.5);
}
.lockctl__icon {
  font-size: 56px;
  line-height: 1;
  color: var(--lock);
}
.lockctl__state {
  font-weight: 600;
  color: var(--lock);
}
.lockctl__actions {
  display: flex;
  gap: 8px;
}
.lockctl__btn {
  padding: 6px 14px;
  border-radius: 6px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: pointer;
}
.lockctl__btn--danger {
  border-color: rgb(var(--v-theme-warning, 251, 140, 0));
}
.lockctl__btn--armed {
  background: rgb(var(--v-theme-error, 176, 0, 32));
  border-color: rgb(var(--v-theme-error, 176, 0, 32));
  color: #fff;
}
.lockctl__btn:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 2px;
}
</style>
