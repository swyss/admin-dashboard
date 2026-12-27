import { defineAppModule } from '@app/core'
import messages from './locales'

export default defineAppModule({
  id: 'settings',
  order: 12,
  titleKey: 'settings.title',
  icon: 'mdi-cog-outline',
  roles: ['admin'],
  messages,
  routes: [{ path: '', name: 'settings', component: () => import('./views/SettingsView.vue') }],
})
