import type { RepoStatus } from '@app/api'
import { api, errorMessage } from '@app/core'
import { defineStore } from 'pinia'
import { ref } from 'vue'

/** Status and synchronisation of the git repositories behind the notes, tasks and ledger apps. */
export const useRepoStore = defineStore('repos', () => {
  const statuses = ref<Record<string, RepoStatus>>({})
  const busy = ref<string | null>(null)
  const error = ref<string | null>(null)

  async function load(): Promise<void> {
    try {
      const list = await api<RepoStatus[]>('/repos')
      statuses.value = Object.fromEntries(list.map((s) => [s.key, s]))
    } catch (err) {
      error.value = errorMessage(err)
    }
  }

  async function sync(key: string): Promise<boolean> {
    busy.value = key
    try {
      const status = await api<RepoStatus>(`/repos/${encodeURIComponent(key)}/sync`, { method: 'POST', timeoutMs: 120_000 })
      statuses.value = { ...statuses.value, [key]: status }
      error.value = null
      return true
    } catch (err) {
      error.value = errorMessage(err)
      await load()
      return false
    } finally {
      busy.value = null
    }
  }

  /** Conflict resolution: local commits go to a backup branch, the remote state wins. */
  async function adoptRemote(key: string): Promise<string | null> {
    busy.value = key
    try {
      const result = await api<{ backupBranch: string }>(`/repos/${encodeURIComponent(key)}/adopt-remote`, { method: 'POST', timeoutMs: 120_000 })
      await load()
      return result.backupBranch
    } catch (err) {
      error.value = errorMessage(err)
      return null
    } finally {
      busy.value = null
    }
  }

  return { statuses, busy, error, load, sync, adoptRemote }
})
