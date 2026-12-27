<script setup lang="ts">
import type { AutomationDevice, DeviceAction } from '@app/api'
import { AuditTimeline, DeviceConfigForm, DeviceStatusChip, formatTime, PropertyList, ThermostatControl, type PropertyItem } from '@app/components'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAutomationStore } from '../store'

const props = defineProps<{ device: AutomationDevice; canOperate: boolean; isAdmin: boolean; intlLocale: string }>()
const emit = defineEmits<{ edit: []; deleted: [] }>()

const { t, tm } = useI18n()
const store = useAutomationStore()
const status = computed(() => tm('automation.status') as unknown as Record<string, string>)
const kinds = computed(() => tm('automation.kinds') as unknown as Record<string, string>)
const actionLabels = computed(() => tm('automation.actions') as unknown as Record<string, string>)
const configLabels = computed(() => tm('automation.config') as unknown as Record<string, string>)
const confirmDelete = ref(false)

watch(
  () => props.device.id,
  (id) => void store.loadDeviceEvents(id),
  { immediate: true },
)

const d = computed(() => props.device)
const online = computed(() => d.value.status === 'online')
const canControl = computed(() => props.canOperate && online.value && !store.isBusy(`control:${d.value.id}`))
const info = computed<PropertyItem[]>(() => [
  { label: t('automation.fields.kind'), value: kinds.value[d.value.kind] ?? d.value.kind },
  { label: t('automation.fields.protocol'), value: d.value.protocol },
  { label: t('automation.fields.gateway'), value: d.value.gatewayId ? (store.byId.get(d.value.gatewayId)?.name ?? `#${d.value.gatewayId}`) : '–' },
  { label: t('automation.fields.room'), value: d.value.room || '–' },
  { label: t('automation.fields.manufacturer'), value: d.value.manufacturer || '–' },
  { label: t('automation.fields.model'), value: d.value.model || '–' },
  { label: t('automation.fields.address'), value: d.value.address || '–', mono: true, copyable: !!d.value.address },
  { label: t('automation.fields.firmware'), value: d.value.firmware || '–', mono: true },
  { label: t('automation.fields.lastSeen'), value: d.value.lastSeenAt ? formatTime(d.value.lastSeenAt, 'datetime', props.intlLocale) : '–' },
  ...(d.value.state.battery !== null && d.value.state.battery !== undefined ? [{ label: t('automation.battery'), value: d.value.state.battery, unit: '%' }] : []),
  ...(d.value.state.rssi !== null && d.value.state.rssi !== undefined ? [{ label: 'RSSI', value: d.value.state.rssi, unit: 'dBm' }] : []),
])
const ACTIONS: { key: DeviceAction; icon: string }[] = [
  { key: 'identify', icon: 'mdi-lightbulb-on-outline' },
  { key: 'test-connection', icon: 'mdi-connection' },
  { key: 'restart', icon: 'mdi-restart' },
  { key: 'firmware-update', icon: 'mdi-update' },
]
const events = computed(() => store.deviceEvents.map((e) => ({ ...e, subject: undefined })))

async function setEnabled(enabled: boolean | null): Promise<void> {
  await store.updateDevice(d.value.id, { enabled: Boolean(enabled) })
  void store.loadDeviceEvents(d.value.id)
}
async function runAction(name: DeviceAction): Promise<void> {
  await store.action(d.value.id, name)
  void store.loadDeviceEvents(d.value.id)
}
async function send(body: { on?: boolean; level?: number; setpoint?: number }): Promise<void> {
  await store.control(d.value.id, body)
  void store.loadDeviceEvents(d.value.id)
}
async function saveConfig(changes: Record<string, string | number | boolean>): Promise<void> {
  await store.updateDevice(d.value.id, { config: changes })
  void store.loadDeviceEvents(d.value.id)
}
async function remove(): Promise<void> {
  confirmDelete.value = false
  if (await store.deleteDevice(d.value.id)) emit('deleted')
}
</script>

<template>
  <div class="d-flex flex-column ga-3" data-testid="device-detail">
    <v-card border flat>
      <v-card-title class="d-flex flex-wrap align-center ga-2">
        <span>{{ d.name }}</span>
        <DeviceStatusChip :status="d.status" :labels="status" size="default" />
        <v-spacer />
        <template v-if="isAdmin">
          <v-switch
            :model-value="d.enabled"
            :label="t('automation.enabled')"
            color="primary"
            density="compact"
            hide-details
            inset
            data-testid="device-enabled"
            @update:model-value="setEnabled"
          />
          <v-btn size="small" variant="text" prepend-icon="mdi-pencil" @click="emit('edit')">{{ t('automation.edit') }}</v-btn>
          <v-btn size="small" variant="text" color="error" prepend-icon="mdi-delete" @click="confirmDelete = true">{{ t('automation.delete') }}</v-btn>
        </template>
      </v-card-title>
      <v-card-text>
        <PropertyList :items="info" :columns="2" :decimals="0" :locale="intlLocale" :labels="{ copy: t('automation.copy'), copied: t('automation.copied') }" />
      </v-card-text>
    </v-card>

    <v-card v-if="d.kind !== 'gateway'" border flat data-testid="device-control">
      <v-card-title>{{ d.kind === 'sensor' ? t('automation.reading') : t('automation.control') }}</v-card-title>
      <v-card-text>
        <div v-if="d.kind === 'sensor'" class="text-h4">
          {{ d.state.value ?? '–' }} <span class="text-body-large text-medium-emphasis">{{ d.config.unit ?? '' }}</span>
        </div>
        <div v-else-if="d.kind === 'controller'" class="d-flex flex-wrap align-center ga-6">
          <ThermostatControl
            :model-value="d.state.setpoint ?? 21"
            :name="t('automation.setpoint')"
            :mode="d.state.on === false ? 'off' : 'heat'"
            :disabled="!canControl"
            :locale="intlLocale"
            @update:model-value="(v: number) => send({ setpoint: v })"
            @update:mode="(m: string) => send({ on: m !== 'off' })"
          />
        </div>
        <div v-else class="d-flex flex-column ga-2" style="max-width: 420px">
          <v-switch
            :model-value="d.state.on ?? false"
            :label="t('automation.power')"
            :disabled="!canControl"
            color="primary"
            hide-details
            inset
            data-testid="device-power"
            @update:model-value="(v: boolean | null) => send({ on: Boolean(v) })"
          />
          <v-slider
            :model-value="d.state.level ?? 0"
            :label="d.kind === 'viewer' ? t('automation.brightness') : t('automation.level')"
            :min="0"
            :max="100"
            :step="5"
            :disabled="!canControl"
            thumb-label
            hide-details
            @end="(v: number) => send({ level: Math.round(v) })"
          />
        </div>
      </v-card-text>
    </v-card>

    <v-card v-if="canOperate" border flat>
      <v-card-title>{{ t('automation.actionsTitle') }}</v-card-title>
      <v-card-text class="d-flex flex-wrap ga-2">
        <v-btn
          v-for="a in ACTIONS"
          :key="a.key"
          size="small"
          variant="tonal"
          :prepend-icon="a.icon"
          :disabled="d.status === 'disabled' || d.status === 'updating' || d.status === 'restarting'"
          :loading="store.isBusy(`action:${d.id}`)"
          :data-testid="`action-${a.key}`"
          @click="runAction(a.key)"
        >
          {{ actionLabels[a.key] }}
        </v-btn>
      </v-card-text>
    </v-card>

    <v-card border flat>
      <v-card-title>{{ t('automation.configuration') }}</v-card-title>
      <v-card-subtitle v-if="!isAdmin">{{ t('automation.configurationReadonly') }}</v-card-subtitle>
      <v-card-text>
        <DeviceConfigForm
          :fields="store.schema[d.kind] ?? []"
          :model-value="d.config"
          :readonly="!isAdmin"
          :saving="store.isBusy(`save:${d.id}`)"
          :field-labels="configLabels"
          :labels="{ save: t('automation.save'), reset: t('automation.cancel') }"
          @save="saveConfig"
        />
      </v-card-text>
    </v-card>

    <v-card border flat>
      <v-card-title>{{ t('automation.history') }}</v-card-title>
      <v-card-text><AuditTimeline :events="events" :max-items="30" :action-labels="actionLabels" :locale="intlLocale" /></v-card-text>
    </v-card>

    <v-dialog v-model="confirmDelete" max-width="420">
      <v-card :title="t('automation.delete')" :text="t('automation.deleteConfirm', { name: d.name })">
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="confirmDelete = false">{{ t('automation.cancel') }}</v-btn>
          <v-btn color="error" variant="flat" data-testid="device-delete-confirm" @click="remove">{{ t('automation.delete') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </div>
</template>
