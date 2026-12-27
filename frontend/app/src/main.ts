import { setUnauthorizedHandler, useAuthStore } from '@app/core'
import { createPinia } from 'pinia'
import { createApp } from 'vue'
import App from './App.vue'
import { modules } from './modules'
import { createAppI18n } from './plugins/i18n'
import { vuetify } from './plugins/vuetify'
import { createAppRouter } from './router'

const app = createApp(App)
const pinia = createPinia()
const router = createAppRouter(modules)

app.use(pinia).use(createAppI18n(modules)).use(vuetify).use(router)

// Expired session: drop user state and send to login, keeping the target.
setUnauthorizedHandler(() => {
  useAuthStore(pinia).invalidate()
  const current = router.currentRoute.value
  if (!current.meta.public) void router.push({ name: 'login', query: { redirect: current.fullPath } })
})

app.mount('#app')
