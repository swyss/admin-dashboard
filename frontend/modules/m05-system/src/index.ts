import { defineAppModule } from '@app/core'
import messages from './locales'

export default defineAppModule({
  id: 'system',
  order: 5,
  titleKey: 'system.title',
  icon: 'mdi-server',
  messages,
  routes: [{ path: '', name: 'system', component: () => import('./views/SystemView.vue') }],
})
