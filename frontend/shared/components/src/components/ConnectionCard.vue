<script setup lang="ts">
import { computed } from 'vue'
import type { ConnectionState, SmartVendor } from '../types'
import { formatTime } from '../utils/format'
import StatusLed from './StatusLed.vue'
import VendorBadge from './VendorBadge.vue'

const props = withDefaults(
  defineProps<{
    vendor: SmartVendor
    state: ConnectionState
    message?: string | null
    devices?: number
    lastSync?: string | null
    tokenExpiresAt?: string | null
    authMode?: string | null
    account?: string | null
    canManage?: boolean
    locale?: string
    labels?: Partial<
      Record<
        | ConnectionState
        | 'devices'
        | 'lastSync'
        | 'tokenExpires'
        | 'mode'
        | 'connect'
        | 'reconnect'
        | 'disconnect'
        | 'refresh'
        | 'account',
        string
      >
    >
  }>(),
  {
    message: null,
    devices: 0,
    lastSync: null,
    tokenExpiresAt: null,
    authMode: null,
    account: null,
    canManage: false,
    locale: undefined,
    labels: () => ({}),
  },
)
const emit = defineEmits<{ connect: []; disconnect: []; refresh: [] }>()

const t = computed(() => ({
  disabled: 'Disabled',
  unconfigured: 'Not set up',
  auth_required: 'Authorization required',
  connecting: 'Connecting',
  connected: 'Connected',
  error: 'Error',
  devices: 'Devices',
  lastSync: 'Last sync',
  tokenExpires: 'Token valid until',
  mode: 'Access',
  connect: 'Connect',
  reconnect: 'Connect again',
  disconnect: 'Disconnect',
  refresh: 'Refresh',
  account: 'Account',
  ...props.labels,
}))
const led = computed(
  () =>
    ({
      connected: 'ok',
      connecting: 'warning',
      auth_required: 'warning',
      error: 'error',
      unconfigured: 'off',
      disabled: 'off',
    })[props.state] as 'ok' | 'warning' | 'error' | 'off',
)
const expiresSoon = computed(
  () => !!props.tokenExpiresAt && new Date(props.tokenExpiresAt).getTime() - Date.now() < 6 * 3600 * 1000,
)
const established = computed(() => props.state === 'connected' || props.state === 'error' || props.state === 'connecting')
</script>

<template>
  <section class="conn" :class="`conn--${state}`" :data-testid="`connection-${vendor}`">
    <header class="conn__head">
      <StatusLed :state="led" :size="12" />
      <VendorBadge :vendor="vendor" size="default" />
      <span class="conn__state" data-testid="connection-state">{{ t[state] }}</span>
    </header>
    <p v-if="message" class="conn__message">{{ message }}</p>
    <dl class="conn__facts">
      <template v-if="account">
        <dt>{{ t.account }}</dt>
        <dd>{{ account }}</dd>
      </template>
      <template v-if="authMode">
        <dt>{{ t.mode }}</dt>
        <dd>{{ authMode }}</dd>
      </template>
      <dt>{{ t.devices }}</dt>
      <dd>{{ devices }}</dd>
      <template v-if="lastSync">
        <dt>{{ t.lastSync }}</dt>
        <dd>{{ formatTime(lastSync, 'datetime', locale) }}</dd>
      </template>
      <template v-if="tokenExpiresAt">
        <dt>{{ t.tokenExpires }}</dt>
        <dd :class="{ 'conn__warn': expiresSoon }">{{ formatTime(tokenExpiresAt, 'datetime', locale) }}</dd>
      </template>
    </dl>
    <div class="conn__body"><slot /></div>
    <footer v-if="canManage" class="conn__actions">
      <slot name="actions">
        <button v-if="established" type="button" class="conn__btn" :data-testid="`connection-refresh-${vendor}`" @click="emit('refresh')">
          {{ t.refresh }}
        </button>
        <button type="button" class="conn__btn conn__btn--primary" :data-testid="`connection-connect-${vendor}`" @click="emit('connect')">
          {{ established ? t.reconnect : t.connect }}
        </button>
        <button v-if="established" type="button" class="conn__btn conn__btn--danger" :data-testid="`connection-disconnect-${vendor}`" @click="emit('disconnect')">
          {{ t.disconnect }}
        </button>
      </slot>
    </footer>
  </section>
</template>

<style scoped>
.conn {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 14px;
  border-radius: 10px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.12);
  background: rgb(var(--v-theme-surface, 255, 255, 255));
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.875rem;
}
.conn--error {
  border-color: rgba(var(--v-theme-error, 176, 0, 32), 0.6);
}
.conn--auth_required {
  border-color: rgba(var(--v-theme-warning, 251, 140, 0), 0.6);
}
.conn__head {
  display: flex;
  align-items: center;
  gap: 8px;
}
.conn__state {
  margin-left: auto;
  font-weight: 600;
}
.conn__message {
  margin: 0;
  font-size: 0.8125rem;
  opacity: 0.8;
}
.conn__facts {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 2px 12px;
  margin: 0;
}
.conn__facts dt {
  opacity: 0.65;
}
.conn__facts dd {
  margin: 0;
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
}
.conn__warn {
  color: rgb(var(--v-theme-warning, 251, 140, 0));
  font-weight: 600;
}
.conn__body:empty {
  display: none;
}
.conn__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.conn__btn {
  padding: 5px 12px;
  border-radius: 6px;
  border: 1px solid rgba(var(--v-theme-on-surface, 0, 0, 0), 0.3);
  background: transparent;
  color: inherit;
  font: inherit;
  cursor: pointer;
}
.conn__btn--primary {
  background: rgb(var(--v-theme-primary, 25, 118, 210));
  border-color: rgb(var(--v-theme-primary, 25, 118, 210));
  color: rgb(var(--v-theme-on-primary, 255, 255, 255));
}
.conn__btn--danger {
  border-color: rgba(var(--v-theme-error, 176, 0, 32), 0.6);
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.conn__btn:focus-visible {
  outline: 2px solid rgb(var(--v-theme-primary, 25, 118, 210));
  outline-offset: 2px;
}
</style>
