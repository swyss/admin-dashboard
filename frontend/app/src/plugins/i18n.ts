import type { AppModule } from '@app/core'
import { safeStorage } from '@app/core'
import { createI18n } from 'vue-i18n'
import de from '../locales/de'
import en from '../locales/en'

export const SUPPORTED_LOCALES = ['de', 'en'] as const
export type AppLocale = (typeof SUPPORTED_LOCALES)[number]
export const LOCALE_KEY = 'app.locale'

type I18nMessages = NonNullable<Parameters<typeof createI18n>[0]['messages']>

function initialLocale(): AppLocale {
  const stored = safeStorage.get(LOCALE_KEY)
  if (stored && (SUPPORTED_LOCALES as readonly string[]).includes(stored)) return stored as AppLocale
  return navigator.language.toLowerCase().startsWith('en') ? 'en' : 'de'
}

export function createAppI18n(modules: readonly AppModule[]) {
  // Module messages live under their module id to avoid key collisions.
  const messages: Record<AppLocale, Record<string, unknown>> = { de: { ...de }, en: { ...en } }
  for (const m of modules) {
    for (const locale of SUPPORTED_LOCALES) {
      const moduleMessages = m.messages?.[locale]
      if (moduleMessages) messages[locale][m.id] = moduleMessages
    }
  }
  return createI18n({
    legacy: false,
    locale: initialLocale(),
    fallbackLocale: 'en',
    // Module messages are plain nested objects; vue-i18n validates them at runtime.
    messages: messages as unknown as I18nMessages,
    datetimeFormats: {
      de: { short: { dateStyle: 'short', timeStyle: 'short' }, long: { dateStyle: 'long', timeStyle: 'short' } },
      en: { short: { dateStyle: 'short', timeStyle: 'short' }, long: { dateStyle: 'long', timeStyle: 'short' } },
    },
    missingWarn: import.meta.env.DEV,
    fallbackWarn: false,
  })
}
