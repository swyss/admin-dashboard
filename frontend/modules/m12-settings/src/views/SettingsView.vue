<script setup lang="ts">
import { AuditTimeline, StatusLed, type AuditEvent, type LedState } from '@app/components'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import ComponentDefaultsEditor from '../components/ComponentDefaultsEditor.vue'
import SettingsSectionCard from '../components/SettingsSectionCard.vue'
import { useSettingsStore, type PropValue, type SettingValue } from '../store'

type Tab = 'overview' | 'integrations' | 'components' | 'history'
const TABS: Tab[] = ['overview', 'integrations', 'components', 'history']

const { t, te, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const store = useSettingsStore()
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))

const tab = computed<Tab>({
  get: () => (TABS.includes(route.query.tab as Tab) ? (route.query.tab as Tab) : 'overview'),
  set: (value) => void router.replace({ query: { ...route.query, tab: value } }),
})
const savedFlash = ref(false)
let flashTimer: ReturnType<typeof setTimeout> | undefined
const confirmResetAll = ref(false)

onMounted(store.load)
onBeforeUnmount(() => clearTimeout(flashTimer))
watch(
  tab,
  (value) => {
    if (value === 'history') void store.loadEvents()
  },
  { immediate: true },
)

const LED: Record<string, LedState> = { ok: 'ok', warning: 'warning', error: 'error', off: 'off' }
/** Integration id -> settings section (edit button) */
const SECTION_OF: Record<string, string> = {
  homeassistant: 'homeassistant',
  weather: 'weather',
  network: 'network',
  'git-notes': 'git',
  'git-tasks': 'git',
  'git-ledger': 'git',
  'git-calendar': 'git',
  process: 'process',
  'smarthome-hue': 'smarthome',
  'smarthome-smartthings': 'smarthome',
  'smarthome-google': 'smarthome',
}

function integrationLabel(id: string): string {
  return te(`settings.integrations.${id}`) ? t(`settings.integrations.${id}`) : id
}
async function editSection(id: string): Promise<void> {
  tab.value = 'integrations'
  await router.isReady()
  requestAnimationFrame(() => document.querySelector(`[data-testid="section-${SECTION_OF[id] ?? id}"]`)?.scrollIntoView({ behavior: 'smooth' }))
}

async function saveSection(values: Record<string, SettingValue | null>, done: (ok: boolean) => void): Promise<void> {
  const ok = await store.save(values)
  done(ok)
  if (ok) {
    savedFlash.value = true
    clearTimeout(flashTimer)
    flashTimer = setTimeout(() => (savedFlash.value = false), 4000)
  }
}
async function saveComponent(name: string, values: Record<string, PropValue>, done: (ok: boolean) => void): Promise<void> {
  done(await store.saveComponent(name, values))
}
async function resetAll(): Promise<void> {
  confirmResetAll.value = false
  await store.resetComponents()
}

const auditEvents = computed<AuditEvent[]>(() =>
  store.events.map((e) => ({
    id: e.id,
    at: e.at,
    actor: e.actor,
    action: e.action,
    level: e.action === 'reset' ? 'warning' : 'info',
    subject: t(`settings.history.scope.${e.scope}`),
    message: e.keys.join(', '),
  })),
)
const actionLabels = computed(() => ({ update: t('settings.history.actions.update'), reset: t('settings.history.actions.reset') }))
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-2">
      <div>
        <h1 class="text-headline-small">{{ t('settings.title') }}</h1>
        <div class="text-body-small text-medium-emphasis">{{ t('settings.subtitle') }}</div>
      </div>
      <v-spacer />
      <v-btn variant="text" prepend-icon="mdi-refresh" :loading="store.loading" @click="store.load">{{ t('settings.reload') }}</v-btn>
    </div>

    <v-tabs v-model="tab" color="primary" class="mb-4">
      <v-tab v-for="id in TABS" :key="id" :value="id" :data-testid="`tab-${id}`">{{ t(`settings.tabs.${id}`) }}</v-tab>
    </v-tabs>

    <v-alert v-if="store.error" type="error" variant="tonal" density="compact" class="mb-3" closable data-testid="settings-error" @click:close="store.error = null">
      {{ store.error }}
    </v-alert>
    <v-alert v-if="savedFlash" type="success" variant="tonal" density="compact" class="mb-3" data-testid="settings-saved">{{ t('settings.saved') }}</v-alert>
    <v-alert v-if="store.state?.restartRequired.length" type="warning" variant="tonal" density="compact" class="mb-3" data-testid="settings-restart">
      {{ t('settings.restartBanner') }} <code>{{ store.state.restartRequired.join(', ') }}</code>
    </v-alert>

    <template v-if="store.state">
      <!-- Overview -->
      <template v-if="tab === 'overview'">
        <v-row>
          <v-col v-for="item in store.state.integrations" :key="item.id" cols="12" sm="6" lg="4" xl="3">
            <v-card border flat class="h-100" :data-testid="`integration-${item.id}`">
              <v-card-text class="d-flex align-start ga-3">
                <StatusLed :state="LED[item.state] ?? 'off'" :size="14" class="mt-1" />
                <div class="flex-grow-1" style="min-width: 0">
                  <div class="text-title-small">{{ integrationLabel(item.id) }}</div>
                  <div class="text-body-small">{{ t(`settings.states.${item.state}`) }}</div>
                  <div class="text-body-small text-medium-emphasis text-truncate" :title="item.detail">{{ item.detail }}</div>
                </div>
                <v-btn size="small" variant="text" :data-testid="`edit-${item.id}`" @click="editSection(item.id)">{{ t('settings.edit') }}</v-btn>
              </v-card-text>
            </v-card>
          </v-col>
        </v-row>

        <v-card border flat class="mt-4">
          <v-card-title>{{ t('settings.infrastructure') }}</v-card-title>
          <v-card-subtitle class="text-wrap">{{ t('settings.infrastructureHint') }}</v-card-subtitle>
          <v-card-text>
            <v-table density="compact" data-testid="infrastructure">
              <tbody>
                <tr v-for="item in store.state.infrastructure" :key="item.key">
                  <td class="text-no-wrap"><code>{{ item.key }}</code></td>
                  <td>{{ item.value }}</td>
                </tr>
              </tbody>
            </v-table>
          </v-card-text>
        </v-card>
      </template>

      <!-- Integrations and application values -->
      <div v-else-if="tab === 'integrations'" class="d-flex flex-column ga-4">
        <SettingsSectionCard
          v-for="section in store.state.sections"
          :key="section.id"
          :section="section"
          :secrets-writable="store.state.secretsWritable"
          :saving="store.saving"
          @save="saveSection"
        />
      </div>

      <!-- Component defaults -->
      <template v-else-if="tab === 'components'">
        <ComponentDefaultsEditor :defaults="store.components" :saving="store.saving" @save="saveComponent" @reset-all="confirmResetAll = true" />
      </template>

      <!-- History -->
      <v-card v-else border flat>
        <v-card-text>
          <AuditTimeline :events="auditEvents" :action-labels="actionLabels" :locale="intlLocale" :empty-label="t('settings.history.empty')" data-testid="settings-history" />
        </v-card-text>
      </v-card>
    </template>
    <v-skeleton-loader v-else type="card, card" />

    <v-dialog v-model="confirmResetAll" max-width="440">
      <v-card :title="t('settings.components.resetAll')">
        <v-card-text>{{ t('settings.components.resetAllConfirm') }}</v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="confirmResetAll = false">{{ t('settings.components.cancel') }}</v-btn>
          <v-btn color="error" variant="flat" @click="resetAll">{{ t('settings.components.confirm') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-container>
</template>
