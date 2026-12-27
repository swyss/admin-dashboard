import type { TaskCreate, TaskList, TaskUpdate } from '@app/api'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

const enc = encodeURIComponent

export interface DueItem {
  list: string
  listTitle: string
  id: string
  text: string
  due: string
}

export const useTasksStore = defineStore('tasks', () => {
  const lists = ref<TaskList[]>([])
  const selected = ref<string | null>(null)
  const loading = ref(false)
  const busy = ref(false)
  const error = ref<string | null>(null)

  const current = computed(() => lists.value.find((l) => l.slug === selected.value) ?? null)

  /** Open tasks with a due date up to `days` ahead (and overdue ones), across all lists. */
  function dueWithin(days: number, today = new Date()): DueItem[] {
    const limit = new Date(today.getFullYear(), today.getMonth(), today.getDate() + days).toLocaleDateString('sv-SE')
    return lists.value
      .flatMap((l) => l.items.filter((i) => !i.done && i.due && i.due <= limit).map((i) => ({ list: l.slug, listTitle: l.title, id: i.id, text: i.text, due: i.due! })))
      .sort((a, b) => a.due.localeCompare(b.due))
  }

  async function load(): Promise<void> {
    loading.value = true
    try {
      lists.value = await api<TaskList[]>('/tasks')
      if (!selected.value || !lists.value.some((l) => l.slug === selected.value)) selected.value = lists.value[0]?.slug ?? null
      error.value = null
    } catch (err) {
      error.value = errorMessage(err)
    } finally {
      loading.value = false
    }
  }

  // Every mutation returns the changed list: replace it in place
  async function run(task: () => Promise<TaskList | undefined>): Promise<boolean> {
    busy.value = true
    try {
      const changed = await task()
      if (changed) {
        lists.value = lists.value.some((l) => l.slug === changed.slug)
          ? lists.value.map((l) => (l.slug === changed.slug ? changed : l))
          : [...lists.value, changed].sort((a, b) => a.title.localeCompare(b.title))
      }
      error.value = null
      return true
    } catch (err) {
      error.value = errorMessage(err)
      return false
    } finally {
      busy.value = false
    }
  }

  const createList = async (title: string, description = '') => {
    let slug: string | null = null
    const ok = await run(async () => {
      const created = await api<TaskList>('/tasks', { method: 'POST', body: { title, description } })
      slug = created.slug
      return created
    })
    if (ok && slug) selected.value = slug
    return ok
  }
  const updateList = (slug: string, body: { title?: string; description?: string }) =>
    run(() => api<TaskList>(`/tasks/${enc(slug)}`, { method: 'PATCH', body }))
  async function deleteList(slug: string): Promise<boolean> {
    const ok = await run(async () => {
      await api(`/tasks/${enc(slug)}`, { method: 'DELETE' })
      return undefined
    })
    if (ok) {
      lists.value = lists.value.filter((l) => l.slug !== slug)
      selected.value = lists.value[0]?.slug ?? null
    }
    return ok
  }
  const add = (slug: string, body: TaskCreate) => run(() => api<TaskList>(`/tasks/${enc(slug)}/items`, { method: 'POST', body }))
  const update = (slug: string, id: string, body: TaskUpdate) =>
    run(() => api<TaskList>(`/tasks/${enc(slug)}/items/${enc(id)}`, { method: 'PATCH', body }))
  const remove = (slug: string, id: string) => run(() => api<TaskList>(`/tasks/${enc(slug)}/items/${enc(id)}`, { method: 'DELETE' }))
  const clearDone = (slug: string) => run(() => api<TaskList>(`/tasks/${enc(slug)}/clear-done`, { method: 'POST' }))
  const reorder = (slug: string, ids: string[]) => run(() => api<TaskList>(`/tasks/${enc(slug)}/order`, { method: 'PUT', body: { ids } }))

  return { lists, selected, current, loading, busy, error, dueWithin, load, createList, updateList, deleteList, add, update, remove, clearDone, reorder }
})
