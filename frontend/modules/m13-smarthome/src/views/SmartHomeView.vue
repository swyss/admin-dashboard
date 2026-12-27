<script setup lang="ts">
import {
  DeviceTile,
  RoomCard,
  SceneGrid,
  VendorBadge,
  formatTime,
  type SmartCommandEvent,
  type SmartDeviceKind,
  type SmartVendor,
} from '@app/components'
import { useAuthStore, usePolling } from '@app/core'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import ConnectionsPanel from '../components/ConnectionsPanel.vue'
import DeviceDialog from '../components/DeviceDialog.vue'
import type messages from '../locales'
import { useSmartHomeStore, type RoomGroup } from '../store'

type Tab = 'rooms' | 'devices' | 'scenes' | 'connections'
const TABS: Tab[] = ['rooms', 'devices', 'scenes', 'connections']

const { t, tm, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const store = useSmartHomeStore()
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const L = computed(() => tm('smarthome.labels') as unknown as (typeof messages.de)['labels'])
const editable = computed(() => auth.canOperate)

usePolling(store.load, 5000)

const tab = computed<Tab>({
  get: () => (TABS.includes(route.query.tab as Tab) ? (route.query.tab as Tab) : 'rooms'),
  set: (value) => void router.replace({ query: { tab: value } }),
})

// Result of the OAuth redirect (?connected=google or ?error=CODE)
const notice = ref<{ type: 'success' | 'error'; text: string } | null>(null)
watch(
  () => [route.query.connected, route.query.error],
  ([connected, error]) => {
    if (connected) notice.value = { type: 'success', text: `${t('smarthome.connections.connected')}: ${String(connected)}` }
    else if (error) notice.value = { type: 'error', text: `${t('smarthome.connections.oauthError')} (${String(error)})` }
    if (connected || error) void router.replace({ query: { tab: 'connections' } })
  },
  { immediate: true },
)

// -- Rooms ---------------------------------------------------------------------------
const roomIcon: Record<string, string> = {
  wohnzimmer: 'mdi-sofa-outline',
  küche: 'mdi-silverware-fork-knife',
  kitchen: 'mdi-silverware-fork-knife',
  schlafzimmer: 'mdi-bed-outline',
  bedroom: 'mdi-bed-outline',
  bad: 'mdi-shower',
  badezimmer: 'mdi-shower',
  eingang: 'mdi-door',
  flur: 'mdi-door',
  büro: 'mdi-desk',
  garten: 'mdi-flower-outline',
}
function roomStats(group: RoomGroup) {
  const lights = group.devices.filter((d) => d.capabilities.includes('on') && (d.kind === 'light' || d.kind === 'plug' || d.kind === 'switch'))
  const on = lights.filter((d) => d.state.on)
  const temps = group.devices.map((d) => d.state.temperature).filter((v): v is number => v != null)
  const hums = group.devices.map((d) => d.state.humidity).filter((v): v is number => v != null)
  const avg = (list: number[]) => (list.length ? list.reduce((a, b) => a + b, 0) / list.length : null)
  const levels = on.map((d) => d.state.brightness).filter((v): v is number => v != null)
  const alerts = group.devices.filter((d) => !d.online || d.state.lock === 'unlocked' || d.state.contact === 'open' || (d.state.battery != null && d.state.battery <= 15))
  return {
    devices: group.devices.length,
    lightsOn: on.length,
    lightsTotal: lights.length,
    temperature: avg(temps),
    humidity: avg(hums),
    brightness: avg(levels),
    alerts: alerts.length,
  }
}
const openRoom = ref<string | null>(null)
const roomDevices = computed(() => store.roomGroups.find((g) => g.key === openRoom.value)?.devices ?? [])
const unassigned = computed(() => {
  const assigned = new Set(store.roomGroups.flatMap((g) => g.devices.map((d) => d.id)))
  return store.devices.filter((d) => !assigned.has(d.id))
})

// -- Devices ------------------------------------------------------------------------
const search = ref('')
const vendorFilter = ref<SmartVendor | null>(null)
const kindFilter = ref<SmartDeviceKind | null>(null)
const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return store.devices.filter(
    (d) =>
      (!vendorFilter.value || d.vendor === vendorFilter.value) &&
      (!kindFilter.value || d.kind === kindFilter.value) &&
      (!q || d.name.toLowerCase().includes(q) || (d.room ?? '').toLowerCase().includes(q)),
  )
})
const vendors = computed(() => [...new Set(store.devices.map((d) => d.vendor))])
const kinds = computed(() => [...new Set(store.devices.map((d) => d.kind))])

const selectedId = ref<string | null>(null)
const selected = computed(() => (selectedId.value ? (store.byId.get(selectedId.value) ?? null) : null))

async function toggle(id: string, on: boolean): Promise<void> {
  await store.command(id, { type: on ? 'on' : 'off' })
}
async function command(command: SmartCommandEvent): Promise<void> {
  if (selectedId.value) await store.command(selectedId.value, { type: command.type, value: command.value ?? null })
}
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-2">
      <div>
        <h1 class="text-headline-small">{{ t('smarthome.title') }}</h1>
        <div class="text-body-small text-medium-emphasis">{{ t('smarthome.subtitle') }}</div>
      </div>
      <div class="d-flex ga-1">
        <template v-for="c in store.state?.connectors ?? []" :key="c.vendor">
          <VendorBadge v-if="c.state === 'connected'" :vendor="c.vendor" />
        </template>
      </div>
      <v-chip v-if="!editable" size="small" variant="outlined" prepend-icon="mdi-eye">{{ t('smarthome.readonly') }}</v-chip>
      <v-spacer />
      <v-btn v-if="editable" variant="text" prepend-icon="mdi-refresh" :loading="store.busy === 'refresh'" data-testid="smarthome-refresh" @click="store.refresh">
        {{ t('smarthome.refresh') }}
      </v-btn>
    </div>

    <v-tabs v-model="tab" color="primary" class="mb-4">
      <v-tab v-for="id in TABS" :key="id" :value="id" :data-testid="`tab-${id}`">{{ t(`smarthome.tabs.${id}`) }}</v-tab>
    </v-tabs>

    <v-alert v-if="notice" :type="notice.type" variant="tonal" density="compact" closable class="mb-3" data-testid="smarthome-notice" @click:close="notice = null">
      {{ notice.text }}
    </v-alert>
    <v-alert v-if="store.error" type="error" variant="tonal" density="compact" closable class="mb-3" data-testid="smarthome-error" @click:close="store.error = null">
      {{ store.error }}
    </v-alert>

    <template v-if="store.state">
      <v-alert v-if="store.devices.length === 0 && tab !== 'connections'" type="info" variant="tonal" class="mb-4">
        {{ auth.isAdmin ? t('smarthome.empty') : t('smarthome.emptyViewer') }}
      </v-alert>

      <!-- Rooms -->
      <template v-if="tab === 'rooms'">
        <div class="sh-grid sh-grid--rooms">
          <RoomCard
            v-for="group in store.roomGroups"
            :key="group.key"
            :name="group.name"
            v-bind="roomStats(group)"
            :icon="roomIcon[group.key] ?? 'mdi-door-open'"
            :editable="editable"
            :locale="intlLocale"
            :labels="L.room"
            :class="{ 'sh-room--open': openRoom === group.key }"
            @open="openRoom = openRoom === group.key ? null : group.key"
            @toggle="(on: boolean) => store.roomCommand(group, { type: on ? 'on' : 'off' })"
            @brightness="(v: number) => store.roomCommand(group, { type: 'brightness', value: v })"
          />
        </div>
        <template v-if="openRoom">
          <h2 class="text-title-medium mt-6 mb-2">{{ store.roomGroups.find((g) => g.key === openRoom)?.name }}</h2>
          <div class="sh-grid">
            <DeviceTile
              v-for="device in roomDevices"
              :key="device.id"
              :device="device"
              :editable="editable"
              :show-room="false"
              :locale="intlLocale"
              :labels="L.tile"
              @toggle="(on: boolean) => toggle(device.id, on)"
              @open="selectedId = device.id"
            />
          </div>
        </template>
        <template v-if="unassigned.length">
          <h2 class="text-title-medium mt-6 mb-2">{{ t('smarthome.noRoom') }}</h2>
          <div class="sh-grid">
            <DeviceTile
              v-for="device in unassigned"
              :key="device.id"
              :device="device"
              :editable="editable"
              :locale="intlLocale"
              :labels="L.tile"
              @toggle="(on: boolean) => toggle(device.id, on)"
              @open="selectedId = device.id"
            />
          </div>
        </template>
      </template>

      <!-- Devices -->
      <template v-else-if="tab === 'devices'">
        <div class="d-flex flex-wrap ga-3 mb-4">
          <v-text-field v-model="search" :label="t('smarthome.filter.search')" prepend-inner-icon="mdi-magnify" density="compact" hide-details clearable style="max-width: 280px" data-testid="device-search" />
          <v-select
            v-model="vendorFilter"
            :items="vendors.map((v) => ({ title: v, value: v }))"
            :label="t('smarthome.filter.vendor')"
            density="compact"
            hide-details
            clearable
            style="max-width: 200px"
          />
          <v-select
            v-model="kindFilter"
            :items="kinds.map((k) => ({ title: t(`smarthome.kinds.${k}`), value: k }))"
            :label="t('smarthome.filter.kind')"
            density="compact"
            hide-details
            clearable
            style="max-width: 200px"
          />
        </div>
        <div class="sh-grid" data-testid="device-grid">
          <DeviceTile
            v-for="device in filtered"
            :key="device.id"
            :device="device"
            :editable="editable"
            :locale="intlLocale"
            :labels="L.tile"
            @toggle="(on: boolean) => toggle(device.id, on)"
            @open="selectedId = device.id"
          />
        </div>
      </template>

      <!-- Scenes -->
      <v-card v-else-if="tab === 'scenes'" border flat>
        <v-card-text>
          <SceneGrid
            :scenes="store.state.scenes"
            :editable="editable"
            :busy-id="store.busy?.startsWith('scene:') ? store.busy.slice(6) : null"
            show-vendor
            :labels="L.scenes"
            @activate="store.activateScene"
          />
        </v-card-text>
      </v-card>

      <!-- Connections -->
      <ConnectionsPanel v-else :locale="intlLocale" />

      <v-card v-if="tab !== 'connections'" border flat class="mt-6">
        <v-card-title class="text-title-medium">{{ t('smarthome.activity') }}</v-card-title>
        <v-card-text>
          <div v-if="store.state.activity.length === 0" class="text-medium-emphasis">{{ t('smarthome.noActivity') }}</div>
          <ul class="sh-activity" data-testid="smarthome-activity">
            <li v-for="(a, i) in store.state.activity.slice(0, 10)" :key="i" :class="{ 'sh-activity--failed': !a.ok }">
              <span class="sh-activity__time">{{ formatTime(a.at, 'time', intlLocale) }}</span>
              <b>{{ a.user }}</b>
              <span>{{ a.target }}: {{ a.action }}</span>
              <span v-if="a.message" class="text-medium-emphasis">– {{ a.message }}</span>
            </li>
          </ul>
        </v-card-text>
      </v-card>
    </template>
    <v-skeleton-loader v-else type="card, card" />

    <DeviceDialog :device="selected" :locale="intlLocale" @close="selectedId = null" @command="command" />
  </v-container>
</template>

<style scoped>
.sh-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
}
.sh-grid--rooms {
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
}
.sh-room--open {
  outline: 2px solid rgb(var(--v-theme-primary));
}
.sh-activity {
  list-style: none;
  margin: 0;
  padding: 0;
  font-size: 0.8125rem;
}
.sh-activity li {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 3px 0;
  border-bottom: 1px solid rgba(var(--v-theme-on-surface), 0.06);
}
.sh-activity__time {
  font-variant-numeric: tabular-nums;
  opacity: 0.65;
}
.sh-activity--failed {
  color: rgb(var(--v-theme-error));
}
</style>
