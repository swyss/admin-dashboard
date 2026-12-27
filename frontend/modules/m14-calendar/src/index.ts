import { defineAppModule } from '@app/core'
import messages from './locales'

export { useCalendarStore } from './store'

export default defineAppModule({
  id: 'calendar',
  order: 14,
  titleKey: 'calendar.title',
  icon: 'mdi-calendar-month',
  messages,
  routes: [{ path: '', name: 'calendar', component: () => import('./views/PlannerPage.vue') }],
})
