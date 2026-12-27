<script setup lang="ts">
import { watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useLocale } from 'vuetify'

const { locale } = useI18n()
const vuetifyLocale = useLocale()

// Keep Vuetify's built-in texts and the document language in sync with i18n.
watch(
  locale,
  (value) => {
    vuetifyLocale.current.value = value
    document.documentElement.lang = value === 'de' ? 'de-CH' : value
  },
  { immediate: true },
)
</script>

<template>
  <v-app>
    <router-view />
  </v-app>
</template>
