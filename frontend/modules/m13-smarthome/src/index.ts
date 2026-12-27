import { defineAppModule } from '@app/core'
import messages from './locales'

export default defineAppModule({
  id: 'smarthome',
  order: 13,
  titleKey: 'smarthome.title',
  icon: 'mdi-home-lightbulb-outline',
  messages,
  routes: [{ path: '', name: 'smarthome', component: () => import('./views/SmartHomeView.vue') }],
})
