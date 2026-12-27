<script setup lang="ts">
import type { DatastoreStat, SystemOverview } from '@app/api'
import {
  CoreLoadGrid,
  DatastoreStatus,
  DiskUsageList,
  formatDuration,
  formatTime,
  KpiTile,
  MemoryBar,
  ProcessTable,
  PropertyList,
  TimeSeriesChart,
  type PropertyItem,
} from '@app/components'
import { api, errorMessage, useAuthStore, usePolling } from '@app/core'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import messages from '../locales'

const { t, tm, locale } = useI18n()
const auth = useAuthStore()
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const L = computed(() => tm('system.labels') as unknown as (typeof messages.de)['labels'])
const detailLabels = computed(() => tm('system.details') as unknown as Record<string, string>)

const data = ref<SystemOverview | null>(null)
const stores = ref<DatastoreStat[]>([])
const error = ref<string | null>(null)

async function load(): Promise<void> {
  try {
    data.value = await api<SystemOverview>('/system')
    error.value = null
  } catch (err) {
    error.value = errorMessage(err)
  }
}
async function loadStores(): Promise<void> {
  try {
    stores.value = await api<DatastoreStat[]>('/system/datastores')
  } catch {
    stores.value = []
  }
}
const { refresh } = usePolling(load, 5000)
const { refresh: refreshStores } = usePolling(loadStores, 30_000)
const reloadAll = () => Promise.all([refresh(), refreshStores()])

const history = computed(() => data.value?.history ?? [])
const memoryPct = computed(() => data.value?.memoryPercent ?? null)
const host = computed<PropertyItem[]>(() => {
  const d = data.value
  if (!d) return []
  return [
    { label: L.value.hostname, value: d.hostname, mono: true },
    { label: L.value.os, value: d.os },
    { label: L.value.python, value: d.python, mono: true },
    { label: L.value.app, value: d.appVersion, mono: true },
    { label: L.value.cores, value: `${d.cpuCount} / ${d.cpuPhysical ?? '–'}` },
    { label: L.value.frequency, value: d.cpuFrequencyMhz, unit: 'MHz' },
    { label: L.value.boot, value: formatTime(d.bootTime, 'datetime', intlLocale.value) },
  ]
})
const temperatures = computed<PropertyItem[]>(() =>
  (data.value?.temperatures ?? []).map((s) => ({ label: s.label, value: s.current, unit: '°C' })),
)
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('system.title') }}</h1>
      <v-chip v-if="data" size="small" variant="outlined" prepend-icon="mdi-server">{{ data.hostname }} · {{ data.os }}</v-chip>
      <v-spacer />
      <v-btn prepend-icon="mdi-refresh" variant="text" @click="reloadAll">{{ t('system.reload') }}</v-btn>
    </div>
    <v-alert v-if="error" type="warning" variant="tonal" class="mb-4" :title="t('system.error')" :text="error" />

    <template v-if="data">
      <v-row density="compact" class="mb-1">
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100" data-testid="kpi-cpu">
            <KpiTile
              :label="t('system.kpi.cpu')"
              :value="data.cpuPercent"
              unit="%"
              :trend="history.map((h) => h.cpu)"
              :status="data.cpuPercent >= 90 ? 'error' : data.cpuPercent >= 70 ? 'warning' : 'ok'"
              :locale="intlLocale"
            />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile
              :label="t('system.kpi.memory')"
              :value="memoryPct"
              unit="%"
              :trend="history.map((h) => h.memory)"
              :status="(memoryPct ?? 0) >= 90 ? 'error' : (memoryPct ?? 0) >= 75 ? 'warning' : 'ok'"
              :locale="intlLocale"
            />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile :label="t('system.kpi.uptime')" :value="data.uptimeSeconds" :display="formatDuration(data.uptimeSeconds)" />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile :label="t('system.kpi.backend')" :value="data.processUptimeSeconds" :display="formatDuration(data.processUptimeSeconds)" />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile :label="t('system.kpi.processes')" :value="data.processCount" :decimals="0" />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile :label="t('system.kpi.load')" :value="data.loadAverage?.[0] ?? null" :display="data.loadAverage ? data.loadAverage.join(' / ') : null" />
          </v-card>
        </v-col>
      </v-row>

      <v-row density="compact">
        <v-col cols="12" lg="8">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('system.usage') }}</v-card-title>
            <v-card-text>
              <TimeSeriesChart
                :times="history.map((h) => h.time)"
                :series="[
                  { name: L.cpu, values: history.map((h) => h.cpu), color: 'primary', type: 'area' },
                  { name: L.memoryShort, values: history.map((h) => h.memory), color: 'warning' },
                ]"
                unit="%"
                :y-min="0"
                :y-max="100"
                time-format="time"
                :label="t('system.usage')"
                :locale="intlLocale"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" lg="4">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('system.host') }}</v-card-title>
            <v-card-text><PropertyList :items="host" :decimals="0" :locale="intlLocale" /></v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('system.cores') }}</v-card-title>
            <v-card-text><CoreLoadGrid :cores="data.cpuPerCore" :core-label="L.core" :locale="intlLocale" /></v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('system.memory') }}</v-card-title>
            <v-card-text>
              <MemoryBar
                :total="data.memoryTotal"
                :used="data.memoryUsed"
                :swap-total="data.swapTotal"
                :swap-used="data.swapUsed"
                :locale="intlLocale"
                :labels="{ memory: L.memory, swap: L.swap, free: L.free }"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('system.disks') }}</v-card-title>
            <v-card-text><DiskUsageList :disks="data.disks" :locale="intlLocale" :empty-label="L.noDisks" /></v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('system.temperatures') }}</v-card-title>
            <v-card-text>
              <PropertyList v-if="temperatures.length" :items="temperatures" :decimals="1" :columns="2" :locale="intlLocale" />
              <p v-else class="text-body-medium text-medium-emphasis">{{ t('system.noTemperatures') }}</p>
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12">
          <v-card border flat data-testid="system-datastores">
            <v-card-title>{{ t('system.datastores') }}</v-card-title>
            <v-card-text>
              <DatastoreStatus
                :stores="stores"
                :detail-labels="detailLabels"
                :locale="intlLocale"
                :labels="{ ok: L.ok, down: L.down, version: L.version, latency: L.latency, uptime: L.uptime }"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12">
          <v-card border flat>
            <v-card-title>{{ t('system.processes') }}</v-card-title>
            <v-card-text>
              <ProcessTable
                v-if="auth.isAdmin"
                :processes="data.processes"
                :locale="intlLocale"
                :labels="{ pid: L.pid, name: L.name, cpu: L.cpu, memory: L.memoryCol, rss: L.rss, empty: L.noProcesses }"
              />
              <p v-else class="text-body-medium text-medium-emphasis">{{ t('system.processesAdminOnly') }}</p>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>
    </template>
    <v-skeleton-loader v-else-if="!error" type="card, card" />
  </v-container>
</template>
