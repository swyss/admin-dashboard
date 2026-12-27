import { defineAppModule } from '@app/core'
import messages from './locales'

const ShowcaseView = () => import('./views/ShowcaseView.vue')

export default defineAppModule({
  id: 'showcase',
  order: 1,
  titleKey: 'showcase.title',
  icon: 'mdi-puzzle',
  messages,
  routes: [
    { path: '', name: 'showcase', component: ShowcaseView },
    { path: ':source(custom|vue|vuetify)/:name', name: 'showcase-item', component: ShowcaseView },
  ],
})
