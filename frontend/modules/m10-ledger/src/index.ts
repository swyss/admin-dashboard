import { defineAppModule } from '@app/core'
import messages from './locales'

export { useLedgerStore } from './store'

export default defineAppModule({
  id: 'ledger',
  order: 10,
  titleKey: 'ledger.title',
  icon: 'mdi-cash-multiple',
  messages,
  routes: [{ path: '', name: 'ledger', component: () => import('./views/LedgerView.vue') }],
})
