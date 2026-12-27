import type { LoginRequest, PasswordChange, User } from '@app/api'
import { api, ApiRequestError } from './api'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const initialized = ref(false)

  const isAuthenticated = computed(() => user.value !== null)
  const isAdmin = computed(() => user.value?.role === 'admin')
  /** Administrators and controllers operate devices and edit shared data */
  const canOperate = computed(() => user.value?.role === 'admin' || user.value?.role === 'controller')

  /** Restores the session from the cookie (once per page load). */
  async function init(): Promise<void> {
    if (initialized.value) return
    try {
      user.value = await api<User>('/auth/me')
    } catch (err) {
      if (!(err instanceof ApiRequestError) || err.status !== 401) console.warn('Session check failed', err)
      user.value = null
    } finally {
      initialized.value = true
    }
  }

  async function login(credentials: LoginRequest): Promise<void> {
    user.value = await api<User>('/auth/login', { method: 'POST', body: credentials })
    initialized.value = true
  }

  async function logout(): Promise<void> {
    try {
      await api('/auth/logout', { method: 'POST' })
    } finally {
      user.value = null
    }
  }

  /** Changes the own password; the backend revokes all other sessions. */
  async function changePassword(body: PasswordChange): Promise<void> {
    await api('/auth/password', { method: 'POST', body })
  }

  /** Called on 401 from any API call (expired session). */
  function invalidate(): void {
    user.value = null
  }

  return { user, initialized, isAuthenticated, isAdmin, canOperate, init, login, logout, changePassword, invalidate }
})
