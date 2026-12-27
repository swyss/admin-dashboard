<script setup lang="ts">
import type { SmartDevice } from '@app/api'
import {
  LightControl,
  LockControl,
  ShadeControl,
  ThermostatDial,
  VendorBadge,
  type SmartCommandEvent,
  type SmartThermostatMode,
} from '@app/components'
import { useAuthStore } from '@app/core'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type messages from '../locales'

const props = defineProps<{ device: SmartDevice | null; locale: string }>()
const emit = defineEmits<{ close: []; command: [command: SmartCommandEvent] }>()

const { t, tm } = useI18n()
const auth = useAuthStore()
const L = computed(() => tm('smarthome.labels') as unknown as (typeof messages.de)['labels'])
const open = computed({
  get: () => props.device !== null,
  set: (value) => {
    if (!value) emit('close')
  },
})
const editable = computed(() => auth.canOperate && !!props.device?.online)
const has = (type: string) => props.device?.capabilities.includes(type as never) ?? false
const isLight = computed(() => has('on') && (props.device?.kind === 'light' || props.device?.kind === 'plug' || props.device?.kind === 'switch'))
const n = (v: number, d = 1) =>
  new Intl.NumberFormat(props.locale, { minimumFractionDigits: d, maximumFractionDigits: d }).format(v)

const values = computed(() => {
  const s = props.device?.state
  if (!s) return []
  const rows: [string, string][] = []
  if (s.temperature != null) rows.push([t('smarthome.details.temperature'), `${n(s.temperature)} °C`])
  if (s.humidity != null) rows.push([t('smarthome.details.humidity'), `${n(s.humidity, 0)} %`])
  if (s.illuminance != null) rows.push([t('smarthome.details.illuminance'), `${n(s.illuminance, 0)} lx`])
  if (s.motion != null) rows.push([t('smarthome.details.motion'), s.motion ? t('smarthome.details.yes') : t('smarthome.details.no')])
  if (s.contact) rows.push([t('smarthome.details.contact'), L.value.tile[s.contact]])
  if (s.power != null) rows.push([t('smarthome.details.power'), `${n(s.power, 0)} W`])
  if (s.energy != null) rows.push([t('smarthome.details.energy'), `${n(s.energy, 1)} kWh`])
  if (s.battery != null) rows.push([t('smarthome.details.battery'), `${n(s.battery, 0)} %`])
  return rows
})
const controllable = computed(() => (props.device?.capabilities.length ?? 0) > 0)

function send(type: SmartCommandEvent['type'], value?: number | string): void {
  emit('command', value === undefined ? { type } : { type, value })
}
</script>

<template>
  <v-dialog v-model="open" max-width="560" scrollable>
    <v-card v-if="device" data-testid="device-dialog">
      <v-card-title class="d-flex align-center ga-2">
        <span class="text-truncate">{{ device.name }}</span>
        <VendorBadge :vendor="device.vendor" />
        <v-spacer />
        <v-btn icon="mdi-close" variant="text" size="small" :aria-label="t('smarthome.close')" @click="emit('close')" />
      </v-card-title>
      <v-card-subtitle>
        {{ t(`smarthome.kinds.${device.kind}`) }}<template v-if="device.room"> · {{ device.room }}</template>
        <template v-if="device.model"> · {{ device.model }}</template>
      </v-card-subtitle>
      <v-card-text class="d-flex flex-column ga-4">
        <v-alert v-if="!device.online" type="warning" variant="tonal" density="compact">{{ t('smarthome.details.offline') }}</v-alert>

        <LightControl v-if="isLight" :state="device.state" :capabilities="device.capabilities" :disabled="!editable" :labels="L.light" @command="(c: SmartCommandEvent) => emit('command', c)" />

        <div v-if="device.kind === 'thermostat'" class="d-flex justify-center">
          <ThermostatDial
            :temperature="device.state.temperature"
            :setpoint="device.state.heatSetpoint"
            :cool-setpoint="device.state.coolSetpoint"
            :mode="device.state.thermostatMode"
            :modes="device.state.thermostatModes"
            :hvac="device.state.hvac"
            :humidity="device.state.humidity"
            :editable="editable"
            :locale="locale"
            :labels="L.thermostat"
            @update:setpoint="(v: number) => send('heat_setpoint', v)"
            @update:cool-setpoint="(v: number) => send('cool_setpoint', v)"
            @update:mode="(m: SmartThermostatMode) => send('thermostat_mode', m)"
          />
        </div>

        <div v-if="device.kind === 'lock'" class="d-flex justify-center">
          <LockControl :state="device.state.lock" :editable="editable" :can-unlock="auth.isAdmin" :labels="L.lock" @lock="send('lock')" @unlock="send('unlock')" />
        </div>

        <div v-if="has('shade_level')" class="d-flex justify-center">
          <ShadeControl :level="device.state.shadeLevel" :editable="editable" :labels="L.shade" @update:level="(v: number) => send('shade_level', v)" />
        </div>

        <v-alert v-if="device.kind === 'camera' || device.kind === 'doorbell'" type="info" variant="tonal" density="compact">
          {{ t('smarthome.details.cameraHint') }}
        </v-alert>
        <p v-else-if="!controllable" class="text-medium-emphasis">{{ t('smarthome.details.notControllable') }}</p>

        <v-table v-if="values.length && device.kind !== 'thermostat'" density="compact" data-testid="device-values">
          <tbody>
            <tr v-for="[label, value] in values" :key="label">
              <td class="text-medium-emphasis">{{ label }}</td>
              <td class="text-right">{{ value }}</td>
            </tr>
          </tbody>
        </v-table>
      </v-card-text>
    </v-card>
  </v-dialog>
</template>
