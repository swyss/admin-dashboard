<script setup lang="ts">
import type { ConnectorStatus } from '@app/api'
import { BridgePairing, ConnectionCard } from '@app/components'
import { useAuthStore } from '@app/core'
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type messages from '../locales'
import { CALLBACK_PATH, extractCode, useSmartHomeStore, type OAuthVendor } from '../store'

defineProps<{ locale: string }>()

const { t, tm } = useI18n()
const auth = useAuthStore()
const store = useSmartHomeStore()
const L = computed(() => tm('smarthome.labels') as unknown as (typeof messages.de)['labels'])
type Vendor = 'hue' | 'smartthings' | 'google'

const status = computed(() => {
  const map = new Map<string, ConnectorStatus>((store.state?.connectors ?? []).map((c) => [c.vendor, c]))
  return (vendor: Vendor): ConnectorStatus => map.get(vendor) ?? { vendor, state: 'unconfigured', devices: 0 }
})
/** Localized hint for states the user has to act on; vendor messages (errors) are shown as they are */
function message(vendor: Vendor): string | null | undefined {
  const s = status.value(vendor)
  if (s.state === 'unconfigured' || s.state === 'auth_required') return t(`smarthome.connections.hints.${vendor}.${s.state}`)
  return s.message
}
const callback = computed(() => `${window.location.origin}${CALLBACK_PATH}`)
const showPairing = ref(false)
const paired = ref(false)
const manual = reactive<Record<OAuthVendor, { open: boolean; redirect: string; state: string; input: string }>>({
  smartthings: { open: false, redirect: '', state: '', input: '' },
  google: { open: false, redirect: 'https://www.google.com', state: '', input: '' },
})
const confirmVendor = ref<Vendor | null>(null)

async function pair(host: string): Promise<void> {
  paired.value = await store.pair(host)
  if (paired.value) showPairing.value = false
}

async function connect(vendor: OAuthVendor): Promise<void> {
  const result = await store.startOAuth(vendor)
  if (result) window.location.assign(result.authorizeUrl)
}

async function openManual(vendor: OAuthVendor): Promise<void> {
  const entry = manual[vendor]
  const result = await store.startOAuth(vendor, entry.redirect.trim())
  if (!result) return
  entry.state = result.state
  window.open(result.authorizeUrl, '_blank', 'noopener,noreferrer')
}

async function submit(vendor: OAuthVendor): Promise<void> {
  const entry = manual[vendor]
  const code = extractCode(entry.input)
  if (!code || !entry.state) return
  if (await store.submitCode(entry.state, code)) {
    entry.open = false
    entry.input = ''
    entry.state = ''
  }
}

async function copy(text: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text)
  } catch {
    /* clipboard not available (http); the field can be copied by hand */
  }
}

async function disconnect(): Promise<void> {
  const vendor = confirmVendor.value
  confirmVendor.value = null
  if (vendor) await store.disconnect(vendor)
}
</script>

<template>
  <div class="d-flex flex-column ga-4">
    <v-alert type="info" variant="tonal" density="compact">
      {{ auth.isAdmin ? t('smarthome.connections.intro') : t('smarthome.connections.adminOnly') }}
    </v-alert>

    <v-row>
      <!-- Philips Hue -->
      <v-col cols="12" lg="4">
        <ConnectionCard
          v-bind="status('hue')"
          :message="message('hue')"
          :can-manage="auth.isAdmin && status('hue').state !== 'unconfigured'"
          :locale="locale"
          :labels="L.connection"
          class="h-100"
        >
          <div class="text-subtitle-2">{{ t('smarthome.connections.hue.title') }}</div>
          <p class="text-body-small text-medium-emphasis mb-2">{{ t('smarthome.connections.hue.text') }}</p>
          <BridgePairing
            v-if="auth.isAdmin && (showPairing || status('hue').state === 'unconfigured')"
            :candidates="store.candidates"
            :busy="store.busy === 'pair'"
            :discovering="store.busy === 'discover'"
            :paired="paired"
            :labels="L.pairing"
            @discover="store.discover"
            @pair="pair"
          />
          <template #actions>
            <v-btn v-if="status('hue').state !== 'unconfigured'" size="small" variant="outlined" @click="store.refresh">
              {{ L.connection.refresh }}
            </v-btn>
            <v-btn v-if="status('hue').state !== 'unconfigured'" size="small" color="primary" variant="flat" data-testid="hue-repair" @click="showPairing = !showPairing">
              {{ L.connection.reconnect }}
            </v-btn>
            <v-btn v-if="status('hue').state !== 'unconfigured'" size="small" color="error" variant="text" @click="confirmVendor = 'hue'">
              {{ L.connection.disconnect }}
            </v-btn>
          </template>
        </ConnectionCard>
      </v-col>

      <!-- SmartThings and Google Nest (OAuth) -->
      <v-col v-for="vendor in ['smartthings', 'google'] as const" :key="vendor" cols="12" lg="4">
        <ConnectionCard v-bind="status(vendor)" :message="message(vendor)" :can-manage="auth.isAdmin" :locale="locale" :labels="L.connection" class="h-100">
          <div class="text-subtitle-2">{{ t(`smarthome.connections.${vendor}.title`) }}</div>
          <p class="text-body-small text-medium-emphasis mb-2">{{ t(`smarthome.connections.${vendor}.text`) }}</p>
          <template v-if="auth.isAdmin">
            <v-text-field
              :model-value="callback"
              :label="t('smarthome.connections.redirect')"
              density="compact"
              readonly
              hide-details
              append-inner-icon="mdi-content-copy"
              :data-testid="`redirect-${vendor}`"
              @click:append-inner="copy(callback)"
            />
            <v-expansion-panels v-model="manual[vendor].open" class="mt-2" flat>
              <v-expansion-panel :value="true" :title="t('smarthome.connections.manual')">
                <v-expansion-panel-text>
                  <p class="text-body-small text-medium-emphasis mb-2">{{ t('smarthome.connections.manualHint') }}</p>
                  <v-text-field v-model="manual[vendor].redirect" :label="t('smarthome.connections.manualRedirect')" density="compact" hide-details class="mb-2" />
                  <v-btn size="small" variant="outlined" class="mb-2" :loading="store.busy === `oauth:${vendor}`" @click="openManual(vendor)">
                    {{ t('smarthome.connections.openAuthorize') }}
                  </v-btn>
                  <v-text-field
                    v-model="manual[vendor].input"
                    :label="t('smarthome.connections.pasteCode')"
                    :disabled="!manual[vendor].state"
                    density="compact"
                    hide-details
                    class="mb-2"
                  />
                  <v-btn size="small" color="primary" :disabled="!manual[vendor].state || !manual[vendor].input" :loading="store.busy === 'code'" @click="submit(vendor)">
                    {{ t('smarthome.connections.submitCode') }}
                  </v-btn>
                </v-expansion-panel-text>
              </v-expansion-panel>
            </v-expansion-panels>
          </template>
          <template #actions>
            <v-btn v-if="status(vendor).state === 'connected' || status(vendor).state === 'error'" size="small" variant="outlined" @click="store.refresh">
              {{ L.connection.refresh }}
            </v-btn>
            <v-btn
              size="small"
              color="primary"
              variant="flat"
              :loading="store.busy === `oauth:${vendor}`"
              :data-testid="`oauth-connect-${vendor}`"
              @click="connect(vendor)"
            >
              {{ status(vendor).state === 'connected' ? L.connection.reconnect : L.connection.connect }}
            </v-btn>
            <v-btn v-if="status(vendor).authMode === 'oauth'" size="small" color="error" variant="text" @click="confirmVendor = vendor">
              {{ L.connection.disconnect }}
            </v-btn>
            <v-btn size="small" variant="text" to="/settings?tab=integrations">{{ t('smarthome.connections.settingsLink') }}</v-btn>
          </template>
        </ConnectionCard>
      </v-col>
    </v-row>

    <v-dialog :model-value="confirmVendor !== null" max-width="420" @update:model-value="confirmVendor = null">
      <v-card :title="L.connection.disconnect">
        <v-card-text>{{ t('smarthome.connections.disconnectConfirm') }}</v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="confirmVendor = null">{{ t('smarthome.connections.cancel') }}</v-btn>
          <v-btn color="error" variant="flat" data-testid="disconnect-confirm" @click="disconnect">{{ t('smarthome.connections.confirm') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </div>
</template>
