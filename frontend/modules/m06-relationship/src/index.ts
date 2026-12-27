import { defineAppModule } from '@app/core'
import messages from './locales'

export { useRelationshipStore } from './store'

export default defineAppModule({
  id: 'relationship',
  order: 6,
  titleKey: 'relationship.title',
  icon: 'mdi-heart-outline',
  messages,
  routes: [{ path: '', name: 'relationship', component: () => import('./views/RelationshipView.vue') }],
})
