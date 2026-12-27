<script setup lang="ts">
import { safeStorage } from '@app/core'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { useDisplay, useTheme } from 'vuetify'
import { modules } from '../modules'
import { LOCALE_KEY, SUPPORTED_LOCALES, type AppLocale } from '../plugins/i18n'
import { THEME_KEY } from '../plugins/vuetify'
import { useAuthStore } from '@app/core'

const { t, locale } = useI18n()
const theme = useTheme()
const router = useRouter()
const auth = useAuthStore()
const { mobile } = useDisplay()

const drawer = ref(!mobile.value)
const rail = ref(false)

const visibleModules = computed(() =>
  modules.filter((m) => !m.roles || (auth.user && m.roles.includes(auth.user.role))),
)

const isDark = computed(() => theme.global.current.value.dark)
function toggleTheme(): void {
  const next = isDark.value ? 'light' : 'dark'
  theme.change(next)
  safeStorage.set(THEME_KEY, next)
}

function setLocale(value: AppLocale): void {
  locale.value = value
  safeStorage.set(LOCALE_KEY, value)
}

async function logout(): Promise<void> {
  await auth.logout()
  await router.push({ name: 'login' })
}

function toggleDrawer(): void {
  if (mobile.value) drawer.value = !drawer.value
  else rail.value = !rail.value
}
</script>

<template>
  <v-navigation-drawer v-model="drawer" :rail="rail && !mobile" :temporary="mobile" :permanent="!mobile">
    <v-list-item class="py-3" :title="t('app.title')" prepend-icon="mdi-view-grid-plus" nav />
    <v-divider />
    <v-list nav density="comfortable" :aria-label="t('app.navigation')">
      <v-list-item
        v-for="m in visibleModules"
        :key="m.id"
        :to="`/${m.id}`"
        :prepend-icon="m.icon"
        :title="t(m.titleKey)"
        :data-testid="`nav-${m.id}`"
        color="primary"
        rounded="lg"
      />
    </v-list>
  </v-navigation-drawer>

  <v-app-bar flat border="b" density="comfortable">
    <v-app-bar-nav-icon :aria-label="t('app.navigation')" @click="toggleDrawer" />
    <v-app-bar-title>{{ t('app.title') }}</v-app-bar-title>

    <v-btn
      :icon="isDark ? 'mdi-weather-sunny' : 'mdi-weather-night'"
      :aria-label="t('app.toggleTheme')"
      data-testid="theme-toggle"
      @click="toggleTheme"
    />

    <v-menu>
      <template #activator="{ props }">
        <v-btn v-bind="props" prepend-icon="mdi-translate" :aria-label="t('app.language')" data-testid="locale-menu">
          {{ locale.toUpperCase() }}
        </v-btn>
      </template>
      <v-list density="compact">
        <v-list-item
          v-for="l in SUPPORTED_LOCALES"
          :key="l"
          :active="l === locale"
          :title="l === 'de' ? 'Deutsch' : 'English'"
          :data-testid="`locale-${l}`"
          @click="setLocale(l)"
        />
      </v-list>
    </v-menu>

    <v-menu v-if="auth.user">
      <template #activator="{ props }">
        <v-btn v-bind="props" class="mr-2" data-testid="user-menu">
          <v-avatar color="primary" size="28" class="mr-2">{{ auth.user.displayName.charAt(0) }}</v-avatar>
          <span class="d-none d-sm-inline">{{ auth.user.displayName }}</span>
        </v-btn>
      </template>
      <v-list density="compact" min-width="200">
        <v-list-item :title="auth.user.username" :subtitle="t(`app.role.${auth.user.role}`)" />
        <v-divider />
        <v-list-item prepend-icon="mdi-logout" :title="t('app.logout')" data-testid="logout" @click="logout" />
      </v-list>
    </v-menu>
  </v-app-bar>

  <v-main>
    <router-view v-slot="{ Component }">
      <component :is="Component" />
    </router-view>
  </v-main>
</template>
