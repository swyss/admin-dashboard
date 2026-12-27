import { defineAppModule } from '@app/core'
import messages from './locales'

export { useAutomationStore } from './store'

export default defineAppModule({
  id: 'automation',
  order: 7,
  titleKey: 'automation.title',
  icon: 'mdi-home-automation',
  messages,
  routes: [{ path: '', name: 'automation', component: () => import('./views/AutomationView.vue') }],
})
