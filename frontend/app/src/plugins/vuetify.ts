import '@mdi/font/css/materialdesignicons.css'
import 'vuetify/styles'
import { createVuetify, type ThemeDefinition } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'
import * as labs from 'vuetify/labs/components'
import { aliases, mdi } from 'vuetify/iconsets/mdi'
import { de, en } from 'vuetify/locale'
import { safeStorage } from '@app/core'

export const THEME_KEY = 'app.theme'

const light: ThemeDefinition = {
  dark: false,
  colors: {
    primary: '#1565c0',
    secondary: '#00897b',
    background: '#f5f7fa',
    surface: '#ffffff',
    success: '#2e7d32',
    warning: '#ef6c00',
    error: '#c62828',
    info: '#0277bd',
  },
}

const dark: ThemeDefinition = {
  dark: true,
  colors: {
    primary: '#64b5f6',
    secondary: '#4db6ac',
    background: '#0f1218',
    surface: '#171b23',
    success: '#66bb6a',
    warning: '#ffa726',
    error: '#ef5350',
    info: '#4fc3f7',
  },
}

function initialTheme(): 'light' | 'dark' {
  const stored = safeStorage.get(THEME_KEY)
  if (stored === 'light' || stored === 'dark') return stored
  return globalThis.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

// All components (incl. labs) are registered because the showcase renders
// every one of them. Feature-only apps should rely on tree shaking instead.
export const vuetify = createVuetify({
  components: { ...components, ...labs },
  directives,
  icons: { defaultSet: 'mdi', aliases, sets: { mdi } },
  locale: { locale: 'de', fallback: 'en', messages: { de, en } },
  theme: { defaultTheme: initialTheme(), themes: { light, dark } },
  defaults: {
    VCard: { rounded: 'lg' },
    VTextField: { variant: 'outlined', density: 'comfortable' },
    VSelect: { variant: 'outlined', density: 'comfortable' },
  },
})
