import type { LedgerEntry, LedgerEntryInput, LedgerMonth, LedgerYear } from '@app/api'
import { monthKey } from '@app/components'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useLedgerStore = defineStore('ledger', () => {
  const month = ref(monthKey(new Date()))
  const data = ref<LedgerMonth | null>(null)
  const year = ref<LedgerYear | null>(null)
  const loading = ref(false)
  const saving = ref(false)
  const error = ref<string | null>(null)

  function fail(err: unknown): void {
    error.value = errorMessage(err)
  }

  async function load(): Promise<void> {
    loading.value = true
    try {
      const y = Number(month.value.slice(0, 4))
      const [m, yearData] = await Promise.all([
        api<LedgerMonth>(`/ledger?month=${month.value}`),
        year.value?.year === y ? Promise.resolve(year.value) : api<LedgerYear>(`/ledger/year?year=${y}`),
      ])
      data.value = m
      year.value = yearData
      error.value = null
    } catch (err) {
      fail(err)
    } finally {
      loading.value = false
    }
  }

  async function mutate(task: () => Promise<unknown>): Promise<boolean> {
    saving.value = true
    try {
      await task()
      year.value = null // totals changed
      await load()
      return true
    } catch (err) {
      fail(err)
      return false
    } finally {
      saving.value = false
    }
  }

  const add = (body: LedgerEntryInput) => mutate(() => api<LedgerEntry>('/ledger/entries', { method: 'POST', body }))
  const update = (id: string, body: LedgerEntryInput) =>
    mutate(() => api<LedgerEntry>(`/ledger/entries/${encodeURIComponent(id)}?month=${month.value}`, { method: 'PUT', body }))
  const remove = (id: string) => mutate(() => api(`/ledger/entries/${encodeURIComponent(id)}?month=${month.value}`, { method: 'DELETE' }))

  return { month, data, year, loading, saving, error, load, add, update, remove }
})
