import { defineAppModule } from '@app/core'
import messages from './locales'

export { useHomeStore } from './store'

export default defineAppModule({
  id: 'home',
  order: 2,
  titleKey: 'home.title',
  icon: 'mdi-home-assistant',
  messages,
  routes: [{ path: '', name: 'home', component: () => import('./views/HomeView.vue') }],
})
