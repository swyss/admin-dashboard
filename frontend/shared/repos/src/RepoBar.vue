<script setup lang="ts">
import { RepoStatusCard } from '@app/components'
import { useAuthStore, usePolling } from '@app/core'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import type { repoMessages } from './messages'
import { useRepoStore } from './store'

/** Repository status of one git-backed app, with sync and conflict resolution. */
const props = defineProps<{
  repoKey: string
  /** i18n namespace of the module (labels under `<ns>.repo`) */
  ns: string
}>()
const emit = defineEmits<{ synced: [] }>()

const { tm, t, locale } = useI18n()
const store = useRepoStore()
const auth = useAuthStore()
const status = computed(() => store.statuses[props.repoKey] ?? null)
const labels = computed(() => tm(`${props.ns}.repo`) as unknown as (typeof repoMessages)['de'])
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const confirm = ref(false)
const notice = ref<string | null>(null)

// Commits are pushed in the background: refresh the status regularly
const { refresh } = usePolling(() => store.load(), 15_000)
defineExpose({ refresh })

async function sync(): Promise<void> {
  if (await store.sync(props.repoKey)) emit('synced')
}
async function resolve(): Promise<void> {
  confirm.value = false
  const branch = await store.adoptRemote(props.repoKey)
  if (branch) {
    notice.value = t(`${props.ns}.repo.resolved`, { branch })
    emit('synced')
  }
}
</script>

<template>
  <div v-if="status" class="mb-4">
    <v-card border flat class="pa-3">
      <RepoStatusCard
        :status="status"
        :busy="store.busy === repoKey"
        :can-sync="auth.canOperate"
        :can-resolve="auth.isAdmin"
        :locale="intlLocale"
        :labels="labels"
        @sync="sync"
        @resolve="confirm = true"
      />
    </v-card>
    <v-alert v-if="store.error" type="warning" variant="tonal" density="compact" class="mt-2" closable :text="store.error" @click:close="store.error = null" />
    <v-alert v-if="notice" type="info" variant="tonal" density="compact" class="mt-2" closable :text="notice" @click:close="notice = null" />
    <v-dialog v-model="confirm" max-width="460">
      <v-card :title="labels.resolve" :text="t(`${ns}.repo.resolveConfirm`, { branch: 'backup/…' })">
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="confirm = false">{{ labels.cancel }}</v-btn>
          <v-btn color="warning" variant="flat" @click="resolve">{{ labels.resolve }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </div>
</template>
