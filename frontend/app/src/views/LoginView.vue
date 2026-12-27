<script setup lang="ts">
import { ApiRequestError } from '@app/core'
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { safeRedirect } from '../utils/redirect'
import { useAuthStore } from '@app/core'

const { t } = useI18n()
const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const username = ref('')
const password = ref('')
const showPassword = ref(false)
const loading = ref(false)
const error = ref<string | null>(null)
const formValid = ref(false)

const required = (v: string) => !!v?.trim() || t('login.required')

async function submit(): Promise<void> {
  if (!formValid.value || loading.value) return
  loading.value = true
  error.value = null
  try {
    await auth.login({ username: username.value.trim(), password: password.value })
    await router.replace(safeRedirect(route.query.redirect))
  } catch (err) {
    const status = err instanceof ApiRequestError ? err.status : 0
    error.value = status === 401 ? t('login.invalid') : status === 429 ? t('login.rateLimited') : t('login.failed')
  } finally {
    password.value = ''
    loading.value = false
  }
}
</script>

<template>
  <v-main class="login">
    <v-container class="fill-height" max-width="440">
      <v-card class="w-100 pa-4" elevation="8">
        <v-card-item>
          <template #prepend>
            <v-avatar color="primary" rounded="lg"><v-icon icon="mdi-view-grid-plus" /></v-avatar>
          </template>
          <v-card-title>{{ t('login.title') }}</v-card-title>
          <v-card-subtitle>{{ t('login.subtitle') }}</v-card-subtitle>
        </v-card-item>
        <v-card-text>
          <v-form v-model="formValid" @submit.prevent="submit">
            <v-text-field
              v-model="username"
              :label="t('login.username')"
              :rules="[required]"
              autocomplete="username"
              prepend-inner-icon="mdi-account"
              maxlength="64"
              autofocus
              data-testid="login-username"
            />
            <v-text-field
              v-model="password"
              :label="t('login.password')"
              :rules="[required]"
              :type="showPassword ? 'text' : 'password'"
              :append-inner-icon="showPassword ? 'mdi-eye-off' : 'mdi-eye'"
              autocomplete="current-password"
              prepend-inner-icon="mdi-lock"
              maxlength="256"
              data-testid="login-password"
              @click:append-inner="showPassword = !showPassword"
            />
            <v-alert v-if="error" type="error" variant="tonal" density="compact" class="mb-4" data-testid="login-error">
              {{ error }}
            </v-alert>
            <v-btn type="submit" color="primary" size="large" block :loading="loading" data-testid="login-submit">
              {{ t('login.submit') }}
            </v-btn>
          </v-form>
        </v-card-text>
      </v-card>
    </v-container>
  </v-main>
</template>

<style scoped>
.login {
  background:
    radial-gradient(circle at 20% 20%, rgba(var(--v-theme-primary), 0.18), transparent 50%),
    radial-gradient(circle at 80% 80%, rgba(var(--v-theme-secondary), 0.18), transparent 50%);
}
</style>
