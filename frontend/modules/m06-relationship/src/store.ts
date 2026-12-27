import type { DateInput, ExpenseInput, RelationshipOverview, RelationshipProfile } from '@app/api'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { ref } from 'vue'

type Id = number | string

export const useRelationshipStore = defineStore('relationship', () => {
  const data = ref<RelationshipOverview | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)
  const saving = ref(false)

  async function load(): Promise<void> {
    loading.value = true
    try {
      data.value = await api<RelationshipOverview>('/relationship')
      error.value = null
    } catch (err) {
      error.value = errorMessage(err)
    } finally {
      loading.value = false
    }
  }

  /** Runs a mutation and reloads the overview (server computes balances and countdowns). */
  async function mutate(task: () => Promise<unknown>): Promise<boolean> {
    saving.value = true
    try {
      await task()
      await load()
      return true
    } catch (err) {
      error.value = errorMessage(err)
      return false
    } finally {
      saving.value = false
    }
  }

  const saveProfile = (body: RelationshipProfile) => mutate(() => api('/relationship/profile', { method: 'PUT', body }))
  const addDate = (body: DateInput) => mutate(() => api('/relationship/dates', { method: 'POST', body }))
  const removeDate = (id: Id) => mutate(() => api(`/relationship/dates/${Number(id)}`, { method: 'DELETE' }))
  const addNote = (body: { text: string; color: string }) => mutate(() => api('/relationship/notes', { method: 'POST', body }))
  const pinNote = (id: Id, pinned: boolean) => mutate(() => api(`/relationship/notes/${Number(id)}`, { method: 'PATCH', body: { pinned } }))
  const removeNote = (id: Id) => mutate(() => api(`/relationship/notes/${Number(id)}`, { method: 'DELETE' }))
  const addIdea = (body: { title: string; category: string; cost: number }) => mutate(() => api('/relationship/ideas', { method: 'POST', body }))
  const toggleIdea = (id: Id, done: boolean) => mutate(() => api(`/relationship/ideas/${Number(id)}`, { method: 'PATCH', body: { done } }))
  const removeIdea = (id: Id) => mutate(() => api(`/relationship/ideas/${Number(id)}`, { method: 'DELETE' }))
  const addExpense = (body: ExpenseInput) => mutate(() => api('/relationship/expenses', { method: 'POST', body }))
  const removeExpense = (id: Id) => mutate(() => api(`/relationship/expenses/${Number(id)}`, { method: 'DELETE' }))
  const settle = () => mutate(() => api('/relationship/expenses/settle', { method: 'POST' }))
  const checkIn = (partner: 'a' | 'b', mood: number) => mutate(() => api('/relationship/moods', { method: 'PUT', body: { partner, mood } }))

  return {
    data,
    loading,
    error,
    saving,
    load,
    saveProfile,
    addDate,
    removeDate,
    addNote,
    pinNote,
    removeNote,
    addIdea,
    toggleIdea,
    removeIdea,
    addExpense,
    removeExpense,
    settle,
    checkIn,
  }
})
