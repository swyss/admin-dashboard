<script setup lang="ts">
import type { Telemetry } from '@app/api'
import {
  ActivityGrid,
  AlarmList,
  DigitalDigit,
  EnergyFlow,
  FreshnessIndicator,
  KpiTile,
  LinearGauge,
  MatrixHeatmap,
  ProcessSymbol,
  RadialGauge,
  RealtimeTrend,
  StackLight,
  StateOfCharge,
  TankLevel,
  ThermometerGauge,
  useRollingBuffer,
  type AlarmEntry,
  type StackLightLayer,
} from '@app/components'
import { useAuthStore, usePolling, useTelemetryStream } from '@app/core'
import { computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import DeviceTable from '../components/DeviceTable.vue'
import { useDashboardStore } from '../store'

const { t, locale } = useI18n()
const store = useDashboardStore()
const auth = useAuthStore()

// -----------------------------------------------------------------------------
// Live telemetry (SSE) feeding rolling trend buffers
// -----------------------------------------------------------------------------
const TREND_CAPACITY = 120
const pvTrend = useRollingBuffer(TREND_CAPACITY)
const loadTrend = useRollingBuffer(TREND_CAPACITY)
const gridTrend = useRollingBuffer(TREND_CAPACITY)

const { data: live, status } = useTelemetryStream((tel: Telemetry) => {
  pvTrend.push(tel.pvPowerKw)
  loadTrend.push(tel.loadPowerKw)
  gridTrend.push(tel.gridPowerKw)
})

const trendSeries = computed(() => [
  { name: t('dashboard.trend.pv'), color: '#f9a825', values: pvTrend.values.value },
  { name: t('dashboard.trend.load'), color: '#1e88e5', values: loadTrend.values.value },
  { name: t('dashboard.trend.grid'), color: '#8e24aa', values: gridTrend.values.value },
])

const statusChip = computed(() =>
  status.value === 'open'
    ? { color: 'success', text: t('dashboard.live'), icon: 'mdi-access-point' }
    : status.value === 'connecting'
      ? { color: 'warning', text: t('dashboard.connecting'), icon: 'mdi-timer-sand' }
      : { color: 'error', text: t('dashboard.disconnected'), icon: 'mdi-access-point-off' },
)

// Plant status stack light derived from unacknowledged alarms
const stackLayers = computed<StackLightLayer[]>(() => {
  const active = store.activeAlarms
  const critical = active.some((a) => a.severity === 'critical')
  const warning = active.some((a) => a.severity === 'warning')
  return [
    { color: '#e53935', state: critical ? 'blink' : 'off', label: 'Critical' },
    { color: '#fdd835', state: warning ? 'on' : 'off', label: 'Warning' },
    { color: '#43a047', state: critical ? 'off' : 'on', label: 'Running' },
  ]
})

const cellRows = computed(() => (live.value?.cellVoltages ?? []).map((_, i) => `${t('dashboard.cells.module')} ${i + 1}`))
const cellColumns = computed(() => Array.from({ length: live.value?.cellVoltages[0]?.length ?? 0 }, (_, i) => String(i + 1)))

// -----------------------------------------------------------------------------
// Initial load + polling for slower data
// -----------------------------------------------------------------------------
// Prefill the trend from the InfluxDB history so it is not empty after a reload
onMounted(async () => {
  const points = await store.loadHistory(TREND_CAPACITY)
  if (pvTrend.values.value.length > 0) return // live data already arrived
  for (const p of points) {
    pvTrend.push(p.pvPowerKw)
    loadTrend.push(p.loadPowerKw)
    gridTrend.push(p.gridPowerKw)
  }
})

// Full load on mount, then only the fast-changing data
let loaded = false
usePolling(() => {
  if (loaded) return store.refresh()
  loaded = true
  return store.load()
}, 15_000)

// Alarms in the format of the shared AlarmList
const alarmEntries = computed<AlarmEntry[]>(() =>
  store.alarms.map((a) => ({
    id: a.id,
    severity: a.severity,
    message: a.message,
    time: a.raisedAt,
    source: a.acknowledgedBy ? `${a.deviceId} · ${t('dashboard.alarms.acknowledgedBy', { user: a.acknowledgedBy })}` : a.deviceId,
    acknowledged: a.acknowledged,
  })),
)
const alarmLabels = computed(() => ({
  critical: t('dashboard.alarms.critical'),
  warning: t('dashboard.alarms.warning'),
  info: t('dashboard.alarms.info'),
  acknowledge: t('dashboard.alarms.acknowledge'),
  acknowledged: t('dashboard.alarms.acknowledged'),
  empty: t('dashboard.alarms.none'),
  all: t('dashboard.alarms.all'),
}))
const numberLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))

</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex align-center flex-wrap ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('dashboard.title') }}</h1>
      <v-chip :color="statusChip.color" size="small" variant="outlined" data-testid="stream-status">
        {{ statusChip.text }}
      </v-chip>
      <FreshnessIndicator
        :timestamp="live?.ts ?? null"
        :stale-after="5"
        :offline-after="30"
        :locale="numberLocale"
        :labels="{
          live: t('dashboard.freshness.live'),
          stale: t('dashboard.freshness.stale'),
          offline: t('dashboard.freshness.offline'),
          never: t('dashboard.freshness.never'),
          updated: t('dashboard.freshness.updated'),
        }"
      />
      <v-spacer />
      <v-btn prepend-icon="mdi-refresh" variant="text" :loading="store.loading" @click="store.load()">
        {{ t('dashboard.reload') }}
      </v-btn>
    </div>

    <v-alert v-if="store.error" type="error" variant="tonal" class="mb-4" :title="t('dashboard.loadError')" :text="store.error" />

    <!-- KPIs ---------------------------------------------------------------->
    <v-row density="compact">
      <v-col cols="12" sm="6" lg="3">
        <v-card border flat class="h-100">
          <v-card-text>
            <KpiTile
              :label="t('dashboard.kpi.devicesOnline')"
              :value="store.kpis?.devicesOnline ?? null"
              :unit="store.kpis ? `/ ${store.kpis.devicesTotal}` : ''"
              :decimals="0"
              :status="store.kpis ? (store.kpis.devicesOnline === store.kpis.devicesTotal ? 'ok' : 'warning') : null"
              :locale="numberLocale"
            />
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" sm="6" lg="3">
        <v-card border flat class="h-100">
          <v-card-text>
            <KpiTile
              :label="t('dashboard.kpi.activeAlarms')"
              :value="store.activeAlarms.length"
              :decimals="0"
              :status="store.activeAlarms.some((a) => a.severity === 'critical') ? 'error' : store.activeAlarms.length ? 'warning' : 'ok'"
              :locale="numberLocale"
            />
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" sm="6" lg="3">
        <v-card border flat class="h-100">
          <v-card-text>
            <KpiTile
              :label="t('dashboard.kpi.energyToday')"
              :value="store.kpis?.energyTodayKwh ?? null"
              unit="kWh"
              :trend="pvTrend.values.value"
              :locale="numberLocale"
            />
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" sm="6" lg="3">
        <v-card border flat class="h-100">
          <v-card-text>
            <KpiTile
              :label="t('dashboard.kpi.availability')"
              :value="store.kpis?.availabilityPct ?? null"
              unit="%"
              :status="store.kpis ? (store.kpis.availabilityPct >= 99 ? 'ok' : 'warning') : null"
              :locale="numberLocale"
            />
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Energy + gauges ------------------------------------------------------->
    <v-row density="compact" class="mt-1">
      <v-col cols="12" lg="5">
        <v-card border flat class="h-100">
          <v-card-title>{{ t('dashboard.energy.title') }}</v-card-title>
          <v-card-text class="d-flex flex-wrap align-center justify-center ga-6">
            <EnergyFlow
              :pv="live?.pvPowerKw ?? 0"
              :grid="live?.gridPowerKw ?? 0"
              :battery="live?.batteryPowerKw ?? 0"
              :load="live?.loadPowerKw ?? 0"
              :soc="live?.socPct ?? null"
              :labels="{
                pv: t('dashboard.energy.pv'),
                grid: t('dashboard.energy.grid'),
                battery: t('dashboard.energy.battery'),
                load: t('dashboard.energy.load'),
              }"
              :size="280"
            />
            <StateOfCharge
              :value="live?.socPct ?? 0"
              :charging="(live?.batteryPowerKw ?? 0) > 0.05"
              :power="live?.batteryPowerKw ?? null"
              :label="t('dashboard.energy.soc')"
              orientation="vertical"
              :size="150"
            />
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" lg="7">
        <v-card border flat class="h-100">
          <v-card-title>{{ t('dashboard.gauges.title') }}</v-card-title>
          <v-card-text class="d-flex flex-wrap align-center justify-space-around ga-4">
            <RadialGauge
              :value="live?.pvPowerKw ?? 0"
              :max="14"
              unit="kW"
              :label="t('dashboard.gauges.pvPower')"
              :zones="[{ from: 10, to: 14, color: 'warning' }]"
              :size="200"
            />
            <div class="d-flex flex-column align-center ga-2">
              <span class="text-label-large text-medium-emphasis">{{ t('dashboard.gauges.frequency') }}</span>
              <DigitalDigit :value="live?.frequencyHz ?? 0" :digits="6" :decimals="3" unit="Hz" :height="40" />
            </div>
            <ThermometerGauge
              :value="live?.batteryTempC ?? 0"
              :min="0"
              :max="60"
              :label="t('dashboard.gauges.batteryTemp')"
              track-extremes
              :height="200"
            />
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Trend ------------------------------------------------------------------>
    <v-row density="compact" class="mt-1">
      <v-col cols="12">
        <v-card border flat>
          <v-card-title>{{ t('dashboard.trend.title') }}</v-card-title>
          <v-card-text>
            <RealtimeTrend :series="trendSeries" :capacity="TREND_CAPACITY" unit="kW" :height="200" :label="t('dashboard.trend.title')" />
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Process + cells -------------------------------------------------------->
    <v-row density="compact" class="mt-1">
      <v-col cols="12" lg="7">
        <v-card border flat class="h-100">
          <v-card-title>{{ t('dashboard.process.title') }}</v-card-title>
          <v-card-text class="d-flex flex-wrap align-end justify-space-around ga-6">
            <TankLevel :value="live?.tankLevelPct ?? 0" :capacity="5000" :label="t('dashboard.process.tank')" :high-alarm="90" :low-alarm="10" />
            <div class="d-flex flex-column ga-4 align-center">
              <ProcessSymbol kind="pump" :active="live?.pumpRunning ?? false" :label="t('dashboard.process.pump')" />
              <ProcessSymbol kind="valve" :active="live?.valveOpen ?? false" :label="t('dashboard.process.valve')" />
            </div>
            <div class="d-flex flex-column ga-6 align-center">
              <LinearGauge
                :value="live?.pressureBar ?? 0"
                :max="6"
                unit="bar"
                :label="t('dashboard.process.pressure')"
                :target="4"
                :zones="[{ from: 5, to: 6, color: 'error' }]"
                :length="220"
                :decimals="2"
              />
              <div class="d-flex align-center ga-3">
                <StackLight :layers="stackLayers" :size="34" :label="t('dashboard.process.status')" />
                <span class="text-label-large">{{ t('dashboard.process.status') }}</span>
              </div>
            </div>
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" lg="5">
        <v-card border flat class="h-100">
          <v-card-title>{{ t('dashboard.cells.title') }}</v-card-title>
          <v-card-text>
            <MatrixHeatmap
              v-if="live"
              :data="live.cellVoltages"
              :min="3.1"
              :max="3.5"
              color-scale="blue-red"
              :row-labels="cellRows"
              :column-labels="cellColumns"
              unit="V"
              :decimals="3"
              :cell-size="24"
              :label="t('dashboard.cells.title')"
            />
            <v-skeleton-loader v-else type="image" />
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <!-- Devices + alarms --------------------------------------------------------->
    <v-row density="compact" class="mt-1">
      <v-col cols="12" xl="8">
        <DeviceTable :devices="store.devices" :loading="store.loading" />
      </v-col>
      <v-col cols="12" xl="4">
        <v-card border flat class="h-100" data-testid="alarm-list">
          <v-card-title>{{ t('dashboard.alarms.title') }}</v-card-title>
          <v-card-text class="alarm-scroll">
            <AlarmList
              :alarms="alarmEntries"
              :acknowledge-disabled="!auth.isAdmin"
              :acknowledge-disabled-reason="t('dashboard.alarms.onlyAdmin')"
              :pending="[...store.pendingAck]"
              :labels="alarmLabels"
              :locale="numberLocale"
              @acknowledge="store.acknowledge"
            />
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <v-row density="compact" class="mt-1">
      <v-col cols="12">
        <v-card border flat>
          <v-card-title>{{ t('dashboard.activity.title') }}</v-card-title>
          <v-card-text>
            <ActivityGrid
              :data="store.activity"
              :locale="locale === 'de' ? 'de-CH' : 'en'"
              :unit="t('dashboard.activity.unit')"
              :less-label="t('dashboard.activity.less')"
              :more-label="t('dashboard.activity.more')"
              color="primary"
            />
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>
  </v-container>
</template>

<style scoped>
.alarm-scroll {
  max-height: 420px;
  overflow-y: auto;
}
</style>
