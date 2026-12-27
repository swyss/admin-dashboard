<script setup lang="ts">
import { formatTime, MarkdownView, TaskListEditor, type TaskDraft } from '@app/components'
import { useAuthStore } from '@app/core'
import { RepoBar } from '@app/repos'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import messages from '../locales'
import { useTasksStore } from '../store'

const { t, tm, locale } = useI18n()
const store = useTasksStore()
const auth = useAuthStore()
const editable = computed(() => auth.canOperate)
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const L = computed(() => tm('tasks') as unknown as (typeof messages)['de'])
const due = computed(() => store.dueWithin(7))
const today = new Date().toLocaleDateString('sv-SE')

onMounted(() => void store.load())

const listDialog = ref(false)
const editing = ref(false)
const form = ref({ title: '', description: '' })
function openCreate(): void {
  editing.value = false
  form.value = { title: '', description: '' }
  listDialog.value = true
}
function openEdit(): void {
  if (!store.current) return
  editing.value = true
  form.value = { title: store.current.title, description: store.current.description }
  listDialog.value = true
}
async function saveList(): Promise<void> {
  const title = form.value.title.trim()
  if (!title) return
  const ok = editing.value && store.current
    ? await store.updateList(store.current.slug, { title, description: form.value.description })
    : await store.createList(title, form.value.description)
  if (ok) listDialog.value = false
}
const deleteOpen = ref(false)
async function deleteList(): Promise<void> {
  deleteOpen.value = false
  if (store.current) await store.deleteList(store.current.slug)
}

const slug = () => store.current!.slug
const onAdd = (d: TaskDraft) => store.add(slug(), { text: d.text, priority: d.priority, due: d.due, tags: d.tags })
const onToggle = (id: string, done: boolean) => store.update(slug(), id, { done })
const onRemove = (id: string) => store.remove(slug(), id)
const onReorder = (ids: string[]) => store.reorder(slug(), ids)
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('tasks.title') }}</h1>
      <v-chip v-if="!editable" size="small" variant="outlined" prepend-icon="mdi-eye">{{ t('tasks.readonlyHint') }}</v-chip>
      <v-spacer />
      <v-btn v-if="editable" color="primary" prepend-icon="mdi-playlist-plus" data-testid="list-new" @click="openCreate">{{ t('tasks.newList') }}</v-btn>
      <v-btn prepend-icon="mdi-refresh" variant="text" :loading="store.loading" @click="store.load()">{{ t('tasks.reload') }}</v-btn>
    </div>

    <RepoBar repo-key="tasks" ns="tasks" @synced="store.load()" />
    <v-alert v-if="store.error" type="warning" variant="tonal" class="mb-4" closable :text="store.error" @click:close="store.error = null" />

    <v-row density="compact">
      <v-col cols="12" md="4" lg="3">
        <v-card border flat class="mb-3">
          <v-card-title>{{ t('tasks.lists') }}</v-card-title>
          <v-list density="compact" nav>
            <v-list-item
              v-for="l in store.lists"
              :key="l.slug"
              :active="l.slug === store.selected"
              :title="l.title"
              :subtitle="t('tasks.openCount', { n: l.open })"
              prepend-icon="mdi-format-list-checkbox"
              :data-testid="`list-${l.slug}`"
              @click="store.selected = l.slug"
            />
            <v-list-item v-if="!store.lists.length" :title="t('tasks.noLists')" disabled />
          </v-list>
        </v-card>
        <v-card border flat data-testid="tasks-due">
          <v-card-title>{{ t('tasks.due') }}</v-card-title>
          <v-card-text>
            <p v-if="!due.length" class="text-body-medium text-medium-emphasis">{{ t('tasks.noDue') }}</p>
            <div v-for="d in due" :key="d.id" class="d-flex ga-2 py-1 text-body-medium">
              <span :class="d.due < today ? 'text-error' : 'text-medium-emphasis'" style="min-width: 84px">{{ formatTime(d.due, 'day', intlLocale) }}</span>
              <a href="#" class="text-decoration-none" @click.prevent="store.selected = d.list">{{ d.text }}</a>
              <v-spacer />
              <span class="text-body-small text-medium-emphasis">{{ d.listTitle }}</span>
            </div>
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" md="8" lg="9">
        <v-card v-if="store.current" border flat data-testid="task-list">
          <v-card-title class="d-flex flex-wrap align-center ga-2">
            {{ store.current.title }}
            <v-spacer />
            <template v-if="editable">
              <v-btn size="small" variant="text" prepend-icon="mdi-pencil" @click="openEdit">{{ t('tasks.edit') }}</v-btn>
              <v-btn size="small" variant="text" prepend-icon="mdi-broom" :disabled="!store.current.done" @click="store.clearDone(store.current.slug)">
                {{ t('tasks.clearDone') }}
              </v-btn>
              <v-btn size="small" variant="text" color="error" prepend-icon="mdi-delete-outline" @click="deleteOpen = true">{{ t('tasks.delete') }}</v-btn>
            </template>
          </v-card-title>
          <v-card-text>
            <MarkdownView v-if="store.current.description" :source="store.current.description" class="mb-3" />
            <TaskListEditor
              :items="store.current.items"
              :editable="editable"
              :locale="intlLocale"
              :labels="L.editor"
              @add="onAdd"
              @toggle="onToggle"
              @remove="onRemove"
              @reorder="onReorder"
            />
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <v-dialog v-model="listDialog" max-width="480">
      <v-card :title="editing ? t('tasks.edit') : t('tasks.newList')">
        <v-form @submit.prevent="saveList">
          <v-card-text class="d-flex flex-column ga-3">
            <v-text-field v-model="form.title" :label="t('tasks.listTitle')" maxlength="80" autofocus data-testid="list-title" />
            <v-textarea v-model="form.description" :label="t('tasks.description')" maxlength="2000" rows="3" />
          </v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="listDialog = false">{{ t('tasks.cancel') }}</v-btn>
            <v-btn type="submit" color="primary" :disabled="!form.title.trim()" :loading="store.busy" data-testid="list-save">
              {{ editing ? t('tasks.save') : t('tasks.create') }}
            </v-btn>
          </v-card-actions>
        </v-form>
      </v-card>
    </v-dialog>

    <v-dialog v-model="deleteOpen" max-width="440">
      <v-card :title="t('tasks.delete')" :text="t('tasks.deleteConfirm', { title: store.current?.title ?? '' })">
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="deleteOpen = false">{{ t('tasks.cancel') }}</v-btn>
          <v-btn color="error" variant="flat" @click="deleteList">{{ t('tasks.delete') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-container>
</template>
