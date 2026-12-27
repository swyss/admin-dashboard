<script setup lang="ts">
import type { AutomationDevice, DeviceCreate, DeviceKind, DeviceUpdate } from '@app/api'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{
  modelValue: boolean
  /** Device to edit; null creates a new one */
  device: AutomationDevice | null
  gateways: readonly AutomationDevice[]
  saving: boolean
}>()
const emit = defineEmits<{
  'update:modelValue': [open: boolean]
  create: [body: DeviceCreate]
  update: [id: number, body: DeviceUpdate]
}>()

const { t, tm } = useI18n()
const KINDS: DeviceKind[] = ['gateway', 'controller', 'viewer', 'sensor', 'actuator']
const PROTOCOLS = ['zigbee', 'zwave', 'matter', 'thread', 'knx', 'modbus', 'mqtt', 'wifi', 'bluetooth', 'ethernet'] as const
const DIRECT = new Set(['wifi', 'ethernet', 'mqtt'])

const form = ref({ name: '', kind: 'sensor' as DeviceKind, protocol: 'zigbee' as (typeof PROTOCOLS)[number], gatewayId: null as number | null, room: '', manufacturer: '', model: '', address: '', firmware: '' })
const formRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null)

watch(
  () => [props.modelValue, props.device] as const,
  ([open, device]) => {
    if (!open) return
    form.value = device
      ? { name: device.name, kind: device.kind, protocol: device.protocol, gatewayId: device.gatewayId, room: device.room, manufacturer: device.manufacturer, model: device.model, address: device.address, firmware: device.firmware }
      : { name: '', kind: 'sensor', protocol: 'zigbee', gatewayId: null, room: '', manufacturer: '', model: '', address: '', firmware: '' }
  },
  { immediate: true },
)

const kinds = computed(() => KINDS.map((k) => ({ value: k, title: (tm('automation.kinds') as unknown as Record<string, string>)[k] ?? k })))
// Only gateways speaking the device protocol are offered
const gatewayItems = computed(() => [
  { value: null, title: t('automation.fields.noGateway') },
  ...props.gateways.filter((g) => g.protocol === form.value.protocol && g.id !== props.device?.id).map((g) => ({ value: g.id, title: g.name })),
])
const needsGateway = computed(() => form.value.kind !== 'gateway' && !DIRECT.has(form.value.protocol))
const required = (v: unknown) => (v !== null && v !== undefined && String(v).trim() !== '') || t('automation.fields.required')
const gatewayRule = (v: unknown) => !needsGateway.value || v !== null || t('automation.fields.required')

async function submit(): Promise<void> {
  if (!formRef.value || !(await formRef.value.validate()).valid) return
  const f = form.value
  const common = { name: f.name.trim(), room: f.room.trim(), manufacturer: f.manufacturer.trim(), model: f.model.trim(), address: f.address.trim() }
  if (props.device) emit('update', props.device.id, { ...common, gatewayId: f.kind === 'gateway' ? null : (f.gatewayId ?? 0) })
  else emit('create', { ...common, kind: f.kind, protocol: f.protocol, gatewayId: f.kind === 'gateway' ? null : f.gatewayId, firmware: f.firmware.trim(), enabled: true, config: {} })
}
</script>

<template>
  <v-dialog :model-value="modelValue" max-width="560" @update:model-value="emit('update:modelValue', $event)">
    <v-card :title="device ? t('automation.edit') : t('automation.addDevice')">
      <v-form ref="formRef" @submit.prevent="submit">
        <v-card-text class="d-flex flex-column ga-3">
          <v-text-field v-model="form.name" :label="t('automation.fields.name')" maxlength="80" :rules="[required]" data-testid="device-name" />
          <div class="d-flex ga-3">
            <v-select v-model="form.kind" :items="kinds" :label="t('automation.fields.kind')" :disabled="!!device" />
            <v-select v-model="form.protocol" :items="[...PROTOCOLS]" :label="t('automation.fields.protocol')" :disabled="!!device" />
          </div>
          <v-select
            v-if="form.kind !== 'gateway'"
            v-model="form.gatewayId"
            :items="gatewayItems"
            :label="t('automation.fields.gateway')"
            :rules="[gatewayRule]"
          />
          <v-text-field v-model="form.room" :label="t('automation.fields.room')" maxlength="80" />
          <div class="d-flex ga-3">
            <v-text-field v-model="form.manufacturer" :label="t('automation.fields.manufacturer')" maxlength="80" />
            <v-text-field v-model="form.model" :label="t('automation.fields.model')" maxlength="80" />
          </div>
          <div class="d-flex ga-3">
            <v-text-field v-model="form.address" :label="t('automation.fields.address')" maxlength="120" />
            <v-text-field v-if="!device" v-model="form.firmware" :label="t('automation.fields.firmware')" maxlength="40" />
          </div>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="emit('update:modelValue', false)">{{ t('automation.cancel') }}</v-btn>
          <v-btn type="submit" color="primary" :loading="saving" data-testid="device-save">{{ t('automation.save') }}</v-btn>
        </v-card-actions>
      </v-form>
    </v-card>
  </v-dialog>
</template>
