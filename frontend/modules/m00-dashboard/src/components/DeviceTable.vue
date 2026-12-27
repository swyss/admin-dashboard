<script setup lang="ts">
import type { Device, DeviceStatus } from '@app/api'
import { StatusLed, type LedState } from '@app/components'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'

defineProps<{ devices: Device[]; loading: boolean }>()
const { t, d } = useI18n()
const search = ref('')

const LED: Record<DeviceStatus, LedState> = { online: 'ok', warning: 'warning', fault: 'error', offline: 'off' }
// VDataTable slot items are untyped; narrow explicitly.
const ledOf = (device: Device) => LED[device.status]

const headers = computed(() => [
  { title: t('dashboard.devices.name'), key: 'name' },
  { title: t('dashboard.devices.type'), key: 'type' },
  { title: t('dashboard.devices.site'), key: 'site' },
  { title: t('dashboard.devices.status'), key: 'status' },
  { title: t('dashboard.devices.firmware'), key: 'firmware' },
  { title: t('dashboard.devices.lastSeen'), key: 'lastSeen' },
])
</script>

<template>
  <v-card border flat>
    <v-card-item>
      <v-card-title>{{ t('dashboard.devices.title') }}</v-card-title>
      <template #append>
        <v-text-field
          v-model="search"
          :label="t('dashboard.devices.search')"
          prepend-inner-icon="mdi-magnify"
          density="compact"
          hide-details
          clearable
          maxlength="100"
          style="min-width: 220px"
        />
      </template>
    </v-card-item>
    <v-data-table
      :headers="headers"
      :items="devices"
      :search="search"
      :loading="loading"
      :items-per-page="8"
      density="comfortable"
      data-testid="device-table"
    >
      <template #[`item.status`]="{ item }">
        <StatusLed :state="ledOf(item)" :blink="item.status === 'fault' ? 'fast' : false" :label="t(`dashboard.devices.statuses.${item.status}`)" :size="12" />
      </template>
      <template #[`item.lastSeen`]="{ item }">{{ d(new Date(item.lastSeen), 'short') }}</template>
    </v-data-table>
  </v-card>
</template>
