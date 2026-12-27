import { defineAppModule } from '@app/core'
import messages from './locales'

export default defineAppModule({
  id: 'process',
  order: 11,
  titleKey: 'process.title',
  icon: 'mdi-factory',
  messages,
  routes: [{ path: '', name: 'process', component: () => import('./views/ProcessView.vue') }],
})
