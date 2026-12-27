import type { Commit, NoteFile, NoteMeta } from '@app/api'
import { api, ApiRequestError, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export interface Draft {
  title: string
  content: string
  tags: string[]
  pinned: boolean
}

const q = (params: Record<string, string>) => new URLSearchParams(params).toString()
const draftOf = (n: NoteFile): Draft => ({ title: n.title, content: n.content, tags: [...n.tags], pinned: n.pinned })

export const useNotesStore = defineStore('notes', () => {
  const notes = ref<NoteMeta[]>([])
  const tags = ref<Record<string, number>>({})
  const query = ref('')
  const tag = ref<string | null>(null)
  const current = ref<NoteFile | null>(null)
  const draft = ref<Draft | null>(null)
  /** Server version after a 409: the user decides between theirs and ours */
  const conflict = ref<NoteFile | null>(null)
  const history = ref<Commit[]>([])
  const loading = ref(false)
  const saving = ref(false)
  const error = ref<string | null>(null)

  const dirty = computed(() => {
    if (!current.value || !draft.value) return false
    const base = draftOf(current.value)
    return JSON.stringify(base) !== JSON.stringify(draft.value)
  })

  function fail(err: unknown): void {
    error.value = errorMessage(err)
  }

  async function load(): Promise<void> {
    loading.value = true
    try {
      const params: Record<string, string> = {}
      if (query.value.trim()) params.q = query.value.trim()
      if (tag.value) params.tag = tag.value
      const [list, tagCounts] = await Promise.all([
        api<NoteMeta[]>(`/notes${Object.keys(params).length ? `?${q(params)}` : ''}`),
        api<Record<string, number>>('/notes/tags'),
      ])
      notes.value = list
      tags.value = tagCounts
      error.value = null
    } catch (err) {
      fail(err)
    } finally {
      loading.value = false
    }
  }

  async function open(path: string): Promise<boolean> {
    try {
      const note = await api<NoteFile>(`/notes/file?${q({ path })}`)
      current.value = note
      draft.value = draftOf(note)
      conflict.value = null
      history.value = []
      return true
    } catch (err) {
      fail(err)
      return false
    }
  }

  function close(): void {
    current.value = null
    draft.value = null
    conflict.value = null
    history.value = []
  }

  async function save(force = false): Promise<boolean> {
    if (!current.value || !draft.value) return false
    saving.value = true
    // force: overwrite after the user reviewed the conflict (based on the server version)
    const baseSha = force && conflict.value ? conflict.value.sha : current.value.sha
    try {
      const saved = await api<NoteFile>('/notes/file', { method: 'PUT', body: { path: current.value.path, ...draft.value, baseSha } })
      current.value = saved
      draft.value = draftOf(saved)
      conflict.value = null
      error.value = null
      await load()
      return true
    } catch (err) {
      if (err instanceof ApiRequestError && err.status === 409) {
        conflict.value = await api<NoteFile>(`/notes/file?${q({ path: current.value.path })}`)
      } else fail(err)
      return false
    } finally {
      saving.value = false
    }
  }

  /** Drops local edits and takes the server version. */
  function takeServer(): void {
    if (!conflict.value) return
    current.value = conflict.value
    draft.value = draftOf(conflict.value)
    conflict.value = null
  }

  async function create(title: string, folder: string): Promise<boolean> {
    try {
      const note = await api<NoteFile>('/notes', { method: 'POST', body: { title, folder, tags: tag.value ? [tag.value] : [] } })
      await load()
      current.value = note
      draft.value = draftOf(note)
      history.value = []
      return true
    } catch (err) {
      fail(err)
      return false
    }
  }

  async function move(destination: string): Promise<boolean> {
    if (!current.value) return false
    try {
      const note = await api<NoteFile>('/notes/move', { method: 'POST', body: { source: current.value.path, destination } })
      current.value = note
      draft.value = draftOf(note)
      await load()
      return true
    } catch (err) {
      fail(err)
      return false
    }
  }

  async function remove(): Promise<boolean> {
    if (!current.value) return false
    try {
      await api(`/notes/file?${q({ path: current.value.path })}`, { method: 'DELETE' })
      close()
      await load()
      return true
    } catch (err) {
      fail(err)
      return false
    }
  }

  async function loadHistory(): Promise<void> {
    if (!current.value) return
    try {
      history.value = await api<Commit[]>(`/notes/history?${q({ path: current.value.path })}`)
    } catch (err) {
      fail(err)
    }
  }

  async function version(sha: string): Promise<string | null> {
    if (!current.value) return null
    try {
      return (await api<{ content: string }>(`/notes/version?${q({ path: current.value.path, commit: sha })}`)).content
    } catch (err) {
      fail(err)
      return null
    }
  }

  return {
    notes,
    tags,
    query,
    tag,
    current,
    draft,
    conflict,
    history,
    loading,
    saving,
    error,
    dirty,
    load,
    open,
    close,
    save,
    takeServer,
    create,
    move,
    remove,
    loadHistory,
    version,
  }
})
