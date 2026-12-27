import { defineAppModule } from '@app/core'
import messages from './locales'

export { useWeatherStore } from './store'

export default defineAppModule({
  id: 'weather',
  order: 3,
  titleKey: 'weather.title',
  icon: 'mdi-weather-partly-cloudy',
  messages,
  routes: [{ path: '', name: 'weather', component: () => import('./views/WeatherView.vue') }],
})
