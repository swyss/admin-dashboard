<script setup lang="ts">
import { CommitHistory, FileTree, MarkdownEditor, TagCloud, TextDiff } from '@app/components'
import { useAuthStore } from '@app/core'
import { RepoBar } from '@app/repos'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import messages from '../locales'
import { useNotesStore } from '../store'

const { t, tm, locale } = useI18n()
const store = useNotesStore()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const editable = computed(() => auth.canOperate)
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const L = computed(() => tm('notes') as unknown as (typeof messages)['de'])

// -----------------------------------------------------------------------------
// Loading, deep links (?path=) and the unsaved-changes guard
// -----------------------------------------------------------------------------
let searchTimer: ReturnType<typeof setTimeout> | null = null
watch(
  () => store.query,
  () => {
    if (searchTimer) clearTimeout(searchTimer)
    searchTimer = setTimeout(() => void store.load(), 250)
  },
)
watch(
  () => store.tag,
  () => void store.load(),
)
onMounted(async () => {
  // Registered before the first await, so that unmounting early cannot leave it behind
  window.addEventListener('beforeunload', onBeforeUnload)
  await store.load()
  const path = typeof route.query.path === 'string' ? route.query.path : null
  if (path) await store.open(path)
})
onBeforeUnmount(() => {
  if (searchTimer) clearTimeout(searchTimer)
  window.removeEventListener('beforeunload', onBeforeUnload)
})
function onBeforeUnload(event: BeforeUnloadEvent): void {
  if (store.dirty) event.preventDefault()
}
onBeforeRouteLeave(() => !store.dirty || window.confirm(t('notes.discardText', { title: store.draft?.title ?? '' })))

const pending = ref<string | null>(null) // note to open after discarding
async function select(path: string): Promise<void> {
  if (store.dirty && path !== store.current?.path) {
    pending.value = path
    return
  }
  await openNote(path)
}
async function openNote(path: string): Promise<void> {
  pending.value = null
  showHistory.value = false
  if (await store.open(path)) void router.replace({ query: { path } })
}

const files = computed(() => store.notes.map((n) => ({ path: n.path, title: n.title, pinned: n.pinned })))

// -----------------------------------------------------------------------------
// Create, move, delete
// -----------------------------------------------------------------------------
const createOpen = ref(false)
const newTitle = ref('')
const newFolder = ref('')
async function create(): Promise<void> {
  if (!newTitle.value.trim()) return
  if (await store.create(newTitle.value.trim(), newFolder.value.trim())) {
    createOpen.value = false
    newTitle.value = ''
    void router.replace({ query: { path: store.current!.path } })
  }
}
const moveOpen = ref(false)
const moveTarget = ref('')
async function move(): Promise<void> {
  if (await store.move(moveTarget.value.trim())) {
    moveOpen.value = false
    void router.replace({ query: { path: store.current!.path } })
  }
}
const deleteOpen = ref(false)
async function remove(): Promise<void> {
  deleteOpen.value = false
  if (await store.remove()) void router.replace({ query: {} })
}

// -----------------------------------------------------------------------------
// History and versions
// -----------------------------------------------------------------------------
const showHistory = ref(false)
const selectedCommit = ref<string | null>(null)
const versionContent = ref<string | null>(null)
async function toggleHistory(): Promise<void> {
  showHistory.value = !showHistory.value
  selectedCommit.value = null
  versionContent.value = null
  if (showHistory.value) await store.loadHistory()
}
async function pickCommit(sha: string): Promise<void> {
  selectedCommit.value = sha
  versionContent.value = await store.version(sha)
}
function restore(): void {
  if (store.draft && versionContent.value !== null) store.draft.content = versionContent.value
}
const editorMode = ref<'edit' | 'split' | 'preview'>('split')
async function save(): Promise<void> {
  if (editable.value && store.dirty) await store.save()
}
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('notes.title') }}</h1>
      <v-chip v-if="!editable" size="small" variant="outlined" prepend-icon="mdi-eye">{{ t('notes.readonlyHint') }}</v-chip>
      <v-spacer />
      <v-btn v-if="editable" color="primary" prepend-icon="mdi-plus" data-testid="note-new" @click="createOpen = true">{{ t('notes.newNote') }}</v-btn>
      <v-btn prepend-icon="mdi-refresh" variant="text" :loading="store.loading" @click="store.load()">{{ t('notes.reload') }}</v-btn>
    </div>

    <RepoBar repo-key="notes" ns="notes" @synced="store.load()" />
    <v-alert v-if="store.error" type="warning" variant="tonal" class="mb-4" closable :text="store.error" @click:close="store.error = null" />

    <v-row density="compact">
      <v-col cols="12" md="4" lg="3">
        <v-card border flat>
          <v-card-text class="d-flex flex-column ga-3">
            <v-text-field
              v-model="store.query"
              :placeholder="t('notes.search')"
              prepend-inner-icon="mdi-magnify"
              density="compact"
              variant="outlined"
              hide-details
              clearable
              data-testid="notes-search"
              @click:clear="store.query = ''"
            />
            <TagCloud v-model="store.tag" :tags="store.tags" :all-label="t('notes.all')" />
            <FileTree :files="files" :selected="store.current?.path ?? null" :root-label="t('notes.all')" :empty-label="t('notes.noNotes')" @select="select" />
          </v-card-text>
        </v-card>
      </v-col>

      <v-col cols="12" md="8" lg="9">
        <v-card v-if="store.current && store.draft" border flat data-testid="note-editor">
          <v-card-text class="d-flex flex-column ga-3">
            <div class="d-flex flex-wrap align-center ga-2">
              <v-text-field
                v-model="store.draft.title"
                :label="t('notes.noteTitle')"
                :readonly="!editable"
                maxlength="120"
                density="compact"
                hide-details
                class="flex-grow-1"
                style="min-width: 220px"
                data-testid="note-title"
              />
              <v-combobox
                v-model="store.draft.tags"
                :label="t('notes.tags')"
                :readonly="!editable"
                multiple
                chips
                closable-chips
                density="compact"
                hide-details
                style="min-width: 200px; max-width: 360px"
              />
              <v-btn
                :icon="store.draft.pinned ? 'mdi-pin' : 'mdi-pin-outline'"
                variant="text"
                :disabled="!editable"
                :aria-label="t('notes.pinned')"
                :aria-pressed="store.draft.pinned"
                @click="store.draft.pinned = !store.draft.pinned"
              />
            </div>
            <div class="d-flex flex-wrap align-center ga-2 text-body-small text-medium-emphasis">
              <span>{{ t('notes.path') }}: <code>{{ store.current.path }}</code></span>
              <v-spacer />
              <span v-if="store.dirty" class="text-warning" data-testid="note-dirty">{{ t('notes.unsaved') }}</span>
              <v-btn size="small" variant="text" prepend-icon="mdi-history" :color="showHistory ? 'primary' : undefined" data-testid="note-history" @click="toggleHistory">
                {{ t('notes.history') }}
              </v-btn>
              <template v-if="editable">
                <v-btn size="small" variant="text" prepend-icon="mdi-folder-move-outline" @click="(moveTarget = store.current.path), (moveOpen = true)">{{ t('notes.move') }}</v-btn>
                <v-btn size="small" variant="text" color="error" prepend-icon="mdi-delete-outline" @click="deleteOpen = true">{{ t('notes.delete') }}</v-btn>
                <v-btn size="small" color="primary" prepend-icon="mdi-content-save" :disabled="!store.dirty" :loading="store.saving" data-testid="note-save" @click="save">
                  {{ t('notes.save') }}
                </v-btn>
              </template>
            </div>
            <MarkdownEditor
              v-model="store.draft.content"
              v-model:mode="editorMode"
              :readonly="!editable"
              :rows="22"
              :labels="L.editor"
              @save="save"
            />
          </v-card-text>
        </v-card>
        <v-card v-else border flat class="pa-8 text-center text-medium-emphasis">
          <v-icon icon="mdi-notebook-outline" size="40" class="mb-2" />
          <div>{{ t('notes.selectNote') }}</div>
        </v-card>

        <v-card v-if="showHistory && store.current" border flat class="mt-3" data-testid="note-history-panel">
          <v-row density="compact" class="pa-3">
            <v-col cols="12" md="4">
              <CommitHistory
                :commits="store.history"
                :selected="selectedCommit"
                :locale="intlLocale"
                :empty-label="L.commits.empty"
                :current-label="L.commits.current"
                @select="pickCommit"
              />
            </v-col>
            <v-col cols="12" md="8">
              <template v-if="versionContent !== null && store.draft">
                <div class="d-flex align-center mb-2">
                  <span class="text-body-medium">{{ t('notes.compare') }}</span>
                  <v-spacer />
                  <v-btn v-if="editable" size="small" variant="tonal" prepend-icon="mdi-restore" :title="t('notes.restoreHint')" data-testid="note-restore" @click="restore">
                    {{ t('notes.restore') }}
                  </v-btn>
                </div>
                <TextDiff :before="versionContent" :after="store.draft.content" :labels="L.diff" />
              </template>
            </v-col>
          </v-row>
        </v-card>
      </v-col>
    </v-row>

    <v-dialog v-model="createOpen" max-width="480">
      <v-card :title="t('notes.newNote')">
        <v-form @submit.prevent="create">
          <v-card-text class="d-flex flex-column ga-3">
            <v-text-field v-model="newTitle" :label="t('notes.noteTitle')" maxlength="120" autofocus :rules="[(v: string) => !!v?.trim() || t('notes.required')]" data-testid="note-new-title" />
            <v-text-field v-model="newFolder" :label="t('notes.folder')" maxlength="200" />
          </v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="createOpen = false">{{ t('notes.cancel') }}</v-btn>
            <v-btn type="submit" color="primary" :disabled="!newTitle.trim()" data-testid="note-create">{{ t('notes.create') }}</v-btn>
          </v-card-actions>
        </v-form>
      </v-card>
    </v-dialog>

    <v-dialog v-model="moveOpen" max-width="480">
      <v-card :title="t('notes.move')">
        <v-form @submit.prevent="move">
          <v-card-text><v-text-field v-model="moveTarget" :label="t('notes.moveTarget')" maxlength="255" /></v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="moveOpen = false">{{ t('notes.cancel') }}</v-btn>
            <v-btn type="submit" color="primary" :disabled="!moveTarget.endsWith('.md') || moveTarget === store.current?.path">{{ t('notes.move') }}</v-btn>
          </v-card-actions>
        </v-form>
      </v-card>
    </v-dialog>

    <v-dialog v-model="deleteOpen" max-width="440">
      <v-card :title="t('notes.delete')" :text="t('notes.deleteConfirm', { title: store.draft?.title ?? '' })">
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="deleteOpen = false">{{ t('notes.cancel') }}</v-btn>
          <v-btn color="error" variant="flat" data-testid="note-delete-confirm" @click="remove">{{ t('notes.delete') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog :model-value="pending !== null" max-width="440" @update:model-value="(open: boolean) => !open && (pending = null)">
      <v-card :title="t('notes.discardTitle')" :text="t('notes.discardText', { title: store.draft?.title ?? '' })">
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="pending = null">{{ t('notes.cancel') }}</v-btn>
          <v-btn color="warning" variant="flat" @click="openNote(pending!)">{{ t('notes.discard') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog :model-value="store.conflict !== null" max-width="900" persistent>
      <v-card v-if="store.conflict && store.draft" :title="t('notes.conflictTitle')" data-testid="note-conflict">
        <v-card-text>
          <p class="mb-3">{{ t('notes.conflictText') }}</p>
          <TextDiff :before="store.conflict.content" :after="store.draft.content" :labels="L.diff" />
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="store.takeServer()">{{ t('notes.takeServer') }}</v-btn>
          <v-btn color="primary" variant="flat" data-testid="note-keep-mine" @click="store.save(true)">{{ t('notes.keepMine') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-container>
</template>
