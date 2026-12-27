<script setup lang="ts">
import type { AutomationDevice } from '@app/api'
import { AuditTimeline, DeviceStatusChip, DeviceTree, KpiTile, PairingPanel } from '@app/components'
import { useAuthStore, usePolling } from '@app/core'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import DeviceDetail from '../components/DeviceDetail.vue'
import DeviceDialog from '../components/DeviceDialog.vue'
import UsersPanel from '../components/UsersPanel.vue'
import { useAutomationStore } from '../store'

const { t, tm, locale } = useI18n()
const store = useAutomationStore()
const auth = useAuthStore()
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const kinds = computed(() => tm('automation.kinds') as unknown as Record<string, string>)
const status = computed(() => tm('automation.status') as unknown as Record<string, string>)
const actionLabels = computed(() => tm('automation.actions') as unknown as Record<string, string>)
const pairingLabels = computed(() => tm('automation.pairing') as unknown as Record<string, string>)

const tab = ref<'devices' | 'gateways' | 'users' | 'log'>('devices')
const filter = ref('')
const selectedId = ref<number | null>(null)
const selected = computed(() => (selectedId.value === null ? null : (store.byId.get(selectedId.value) ?? null)))
const dialogOpen = ref(false)
const editing = ref<AutomationDevice | null>(null)

// Device state changes (heartbeat, updates) are polled
const { refresh } = usePolling(async () => {
  await Promise.all([store.loadDevices(), store.loadSchema()])
  if (tab.value === 'log') await store.loadEvents()
  if (tab.value === 'gateways' && auth.isAdmin) await Promise.all(store.gateways.map((g) => store.loadPairing(g.id)))
}, 10_000)
watch(tab, () => void refresh())

const auditEvents = computed(() => store.events.map((e) => ({ ...e, subject: e.deviceName })))
const childCount = (id: number) => store.devices.filter((d) => d.gatewayId === id).length

function openCreate(): void {
  editing.value = null
  dialogOpen.value = true
}
async function onCreate(body: Parameters<typeof store.createDevice>[0]): Promise<void> {
  const created = await store.createDevice(body)
  if (created) {
    dialogOpen.value = false
    selectedId.value = created.id
  }
}
async function onUpdate(id: number, body: Parameters<typeof store.updateDevice>[1]): Promise<void> {
  if (await store.updateDevice(id, body)) dialogOpen.value = false
}
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('automation.title') }}</h1>
      <v-chip v-if="!auth.canOperate" size="small" variant="outlined" prepend-icon="mdi-eye">{{ t('automation.readonlyHint') }}</v-chip>
      <v-spacer />
      <v-btn prepend-icon="mdi-refresh" variant="text" @click="refresh()">{{ t('automation.reload') }}</v-btn>
    </div>
    <v-alert v-if="store.error" type="warning" variant="tonal" class="mb-4" closable :text="store.error" @click:close="store.error = null" />

    <v-row v-if="store.summary" density="compact" class="mb-2">
      <v-col v-for="k in ['total', 'online', 'offline', 'disabled'] as const" :key="k" cols="6" md="3">
        <v-card border flat class="pa-3" :data-testid="`kpi-${k}`">
          <KpiTile
            :label="t(`automation.kpi.${k}`)"
            :value="store.summary[k]"
            :decimals="0"
            :status="k === 'offline' ? (store.summary.offline ? 'error' : 'ok') : null"
          />
        </v-card>
      </v-col>
    </v-row>

    <v-tabs v-model="tab" class="mb-3" density="compact">
      <v-tab value="devices" prepend-icon="mdi-devices">{{ t('automation.tabs.devices') }}</v-tab>
      <v-tab value="gateways" prepend-icon="mdi-router-wireless">{{ t('automation.tabs.gateways') }}</v-tab>
      <v-tab value="users" prepend-icon="mdi-account-key" data-testid="tab-users">{{ t('automation.tabs.users') }}</v-tab>
      <v-tab value="log" prepend-icon="mdi-history" data-testid="tab-log">{{ t('automation.tabs.log') }}</v-tab>
    </v-tabs>

    <v-window v-model="tab">
      <v-window-item value="devices">
        <v-row density="compact">
          <v-col cols="12" md="5" lg="4">
            <v-card border flat>
              <v-card-text>
                <div class="d-flex ga-2 mb-2">
                  <v-text-field v-model="filter" :placeholder="t('automation.search')" prepend-inner-icon="mdi-magnify" density="compact" variant="outlined" hide-details clearable />
                  <v-btn v-if="auth.isAdmin" icon="mdi-plus" variant="tonal" :aria-label="t('automation.addDevice')" data-testid="device-add" @click="openCreate" />
                </div>
                <DeviceTree
                  :devices="store.devices"
                  :selected-id="selectedId"
                  :filter="filter ?? ''"
                  :kind-labels="kinds"
                  :status-labels="status"
                  :labels="{ direct: t('automation.fields.noGateway') }"
                  @select="(id: number) => (selectedId = id)"
                />
              </v-card-text>
            </v-card>
          </v-col>
          <v-col cols="12" md="7" lg="8">
            <DeviceDetail
              v-if="selected"
              :device="selected"
              :can-operate="auth.canOperate"
              :is-admin="auth.isAdmin"
              :intl-locale="intlLocale"
              @edit="((editing = selected), (dialogOpen = true))"
              @deleted="selectedId = null"
            />
            <v-card v-else border flat class="pa-8 text-center text-medium-emphasis">
              <v-icon icon="mdi-gesture-tap" size="40" class="mb-2" />
              <div>{{ t('automation.selectDevice') }}</div>
            </v-card>
          </v-col>
        </v-row>
      </v-window-item>

      <v-window-item value="gateways">
        <p v-if="!store.gateways.length" class="text-medium-emphasis">{{ t('automation.noGateways') }}</p>
        <v-row density="compact">
          <v-col v-for="g in store.gateways" :key="g.id" cols="12" lg="6">
            <v-card border flat class="h-100" :data-testid="`gateway-${g.id}`">
              <v-card-title class="d-flex align-center ga-2">
                <v-icon icon="mdi-router-wireless" size="20" />
                {{ g.name }}
                <DeviceStatusChip :status="g.status" :labels="status" />
                <v-spacer />
                <span class="text-body-small text-medium-emphasis">{{ g.protocol }} · {{ t('automation.devicesOnGateway', { n: childCount(g.id) }) }}</span>
              </v-card-title>
              <v-card-text>
                <PairingPanel
                  v-if="auth.isAdmin"
                  :gateway-name="`${g.manufacturer} ${g.model}`.trim() || g.name"
                  :expires-at="store.pairings[g.id]?.expiresAt ?? null"
                  :candidates="store.pairings[g.id]?.candidates ?? []"
                  :disabled="g.status !== 'online' || store.isBusy(`pairing:${g.id}`)"
                  :kind-labels="kinds"
                  :labels="pairingLabels"
                  @start="store.startPairing(g.id)"
                  @stop="store.stopPairing(g.id)"
                  @accept="(cid: string, name: string, room: string) => store.acceptCandidate(g.id, cid, name, room)"
                />
                <p v-else class="text-body-medium text-medium-emphasis">{{ t('automation.pairingAdminOnly') }}</p>
              </v-card-text>
            </v-card>
          </v-col>
        </v-row>
      </v-window-item>

      <v-window-item value="users">
        <UsersPanel :intl-locale="intlLocale" />
      </v-window-item>

      <v-window-item value="log">
        <v-card border flat data-testid="automation-log">
          <v-card-text>
            <AuditTimeline :events="auditEvents" :max-items="200" :action-labels="actionLabels" :locale="intlLocale" />
          </v-card-text>
        </v-card>
      </v-window-item>
    </v-window>

    <DeviceDialog
      v-model="dialogOpen"
      :device="editing"
      :gateways="store.gateways"
      :saving="store.isBusy('save') || (editing !== null && store.isBusy(`save:${editing.id}`))"
      @create="onCreate"
      @update="onUpdate"
    />
  </v-container>
</template>
