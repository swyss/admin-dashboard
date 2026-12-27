import { defineAppModule } from '@app/core'
import messages from './locales'

export { useDashboardStore } from './store'

export default defineAppModule({
  id: 'dashboard',
  order: 0,
  titleKey: 'dashboard.title',
  icon: 'mdi-view-dashboard',
  messages,
  routes: [{ path: '', name: 'dashboard', component: () => import('./views/DashboardView.vue') }],
})
