import { defineAppModule } from '@app/core'
import messages from './locales'

export { useTasksStore } from './store'

export default defineAppModule({
  id: 'tasks',
  order: 9,
  titleKey: 'tasks.title',
  icon: 'mdi-format-list-checks',
  messages,
  routes: [{ path: '', name: 'tasks', component: () => import('./views/TasksView.vue') }],
})
