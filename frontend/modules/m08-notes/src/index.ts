import { defineAppModule } from '@app/core'
import messages from './locales'

export { useNotesStore } from './store'

export default defineAppModule({
  id: 'notes',
  order: 8,
  titleKey: 'notes.title',
  icon: 'mdi-notebook-outline',
  messages,
  routes: [{ path: '', name: 'notes', component: () => import('./views/NotesView.vue') }],
})
