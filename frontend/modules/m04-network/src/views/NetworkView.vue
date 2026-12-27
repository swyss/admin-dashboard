<script setup lang="ts">
import type { NetworkOverview } from '@app/api'
import {
  ConnectionStateBar,
  formatBitRate,
  InterfaceList,
  KpiTile,
  PortTable,
  ProbeList,
  ThroughputChart,
} from '@app/components'
import { api, errorMessage, useAuthStore, usePolling } from '@app/core'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import messages from '../locales'

const { t, tm, locale } = useI18n()
const auth = useAuthStore()
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const L = computed(() => tm('network.labels') as unknown as (typeof messages.de)['labels'])

const data = ref<NetworkOverview | null>(null)
const error = ref<string | null>(null)
const probing = ref(false)

async function load(): Promise<void> {
  try {
    data.value = await api<NetworkOverview>('/network')
    error.value = null
  } catch (err) {
    error.value = errorMessage(err)
  }
}
const { refresh } = usePolling(load, 5000)

async function probeNow(): Promise<void> {
  probing.value = true
  try {
    data.value = await api<NetworkOverview>('/network/probes/run', { method: 'POST', timeoutMs: 30_000 })
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    probing.value = false
  }
}

const external = computed(() => (data.value?.interfaces ?? []).filter((i) => i.name !== 'lo' && !i.name.toLowerCase().startsWith('loopback')))
const rate = computed(() => ({
  rx: external.value.reduce((s, i) => s + i.rxRate, 0),
  tx: external.value.reduce((s, i) => s + i.txRate, 0),
}))
const rxTrend = computed(() => (data.value?.throughput ?? []).slice(-30).map((p) => p.rxRate))
const txTrend = computed(() => (data.value?.throughput ?? []).slice(-30).map((p) => p.txRate))
const probes = computed(() => data.value?.probes ?? [])
const reachable = computed(() => probes.value.filter((p) => p.ok).length)
const latency = computed(() => {
  const values = probes.value.map((p) => p.latencyMs).filter((v): v is number => v !== null && v !== undefined)
  return values.length ? values.reduce((a, b) => a + b, 0) / values.length : null
})
const established = computed(() => data.value?.connections.find((c) => c.state === 'ESTABLISHED')?.count ?? 0)
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('network.title') }}</h1>
      <v-chip v-if="data" size="small" variant="outlined" prepend-icon="mdi-server-network">{{ t('network.host') }}: {{ data.hostname }}</v-chip>
      <v-spacer />
      <v-btn v-if="auth.isAdmin" variant="tonal" prepend-icon="mdi-lan-check" :loading="probing" data-testid="probe-now" @click="probeNow">
        {{ t('network.probeNow') }}
      </v-btn>
      <v-btn prepend-icon="mdi-refresh" variant="text" @click="refresh()">{{ t('network.reload') }}</v-btn>
    </div>
    <v-alert v-if="error" type="warning" variant="tonal" class="mb-4" :title="t('network.error')" :text="error" />

    <template v-if="data">
      <v-row density="compact" class="mb-1">
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile :label="t('network.kpi.interfaces')" :value="external.filter((i) => i.isUp).length" :decimals="0" />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100" data-testid="kpi-download">
            <KpiTile :label="t('network.kpi.download')" :value="rate.rx" :display="formatBitRate(rate.rx, intlLocale)" :trend="rxTrend" />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile :label="t('network.kpi.upload')" :value="rate.tx" :display="formatBitRate(rate.tx, intlLocale)" :trend="txTrend" />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile :label="t('network.kpi.established')" :value="established" :decimals="0" />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile
              :label="t('network.kpi.reachable')"
              :value="reachable"
              :unit="`/ ${probes.length}`"
              :decimals="0"
              :status="probes.length === 0 ? null : reachable === probes.length ? 'ok' : reachable === 0 ? 'error' : 'warning'"
            />
          </v-card>
        </v-col>
        <v-col cols="6" md="2">
          <v-card border flat class="pa-3 h-100">
            <KpiTile :label="t('network.kpi.latency')" :value="latency" unit="ms" :locale="intlLocale" />
          </v-card>
        </v-col>
      </v-row>

      <v-row density="compact">
        <v-col cols="12" lg="6">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('network.throughput') }}</v-card-title>
            <v-card-text>
              <ThroughputChart :points="data.throughput" :locale="intlLocale" :labels="{ rx: L.download, tx: L.upload, title: t('network.throughput') }" />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" lg="6">
          <v-card border flat class="h-100" data-testid="network-probes">
            <v-card-title>{{ t('network.probes') }}</v-card-title>
            <v-card-subtitle class="text-wrap">{{ t('network.probesHint', { s: data.probeIntervalSeconds }) }}</v-card-subtitle>
            <v-card-text>
              <ProbeList
                :probes="data.probes"
                :locale="intlLocale"
                :labels="{ ok: L.ok, failed: L.failed, pending: L.pending, availability: L.availability, empty: L.noProbes }"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12">
          <v-card border flat>
            <v-card-title>{{ t('network.interfaces') }}</v-card-title>
            <v-card-text>
              <InterfaceList
                :interfaces="data.interfaces"
                :locale="intlLocale"
                :labels="{ up: L.up, down: L.down, rx: L.rx, tx: L.tx, errors: L.errors, empty: L.empty }"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('network.connections') }}</v-card-title>
            <v-card-text>
              <p v-if="!data.connectionsAvailable" class="text-body-medium text-medium-emphasis">{{ t('network.connectionsUnavailable') }}</p>
              <ConnectionStateBar v-else :states="data.connections" :labels="{ total: L.total, empty: L.noConnections }" />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('network.ports') }}</v-card-title>
            <v-card-text>
              <PortTable
                :ports="data.listening"
                :labels="{ port: L.port, protocol: L.protocol, address: L.address, service: L.service, empty: L.noPorts, exposed: L.exposed }"
              />
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>
    </template>
    <v-skeleton-loader v-else-if="!error" type="card, card" />
  </v-container>
</template>
