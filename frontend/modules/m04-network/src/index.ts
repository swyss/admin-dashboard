import { defineAppModule } from '@app/core'
import messages from './locales'

export default defineAppModule({
  id: 'network',
  order: 4,
  titleKey: 'network.title',
  icon: 'mdi-lan',
  messages,
  routes: [{ path: '', name: 'network', component: () => import('./views/NetworkView.vue') }],
})
