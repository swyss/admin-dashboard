import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import CalendarView from '../src/components/CalendarView.vue'
import PlantCard from '../src/components/PlantCard.vue'
import TodoList from '../src/components/TodoList.vue'
import WeatherCard from '../src/components/WeatherCard.vue'
import WeatherIcon from '../src/components/WeatherIcon.vue'
import type { PlantInfo, TodoEntry, WeatherData } from '../src/types'
import { eventsOnDay, layoutDay, monthGrid, placeEvents, visibleRange } from '../src/utils/calendar-grid'

const vuetify = createVuetify({ components })
const global = { plugins: [vuetify] }

describe('calendar grid utilities', () => {
  it('builds a Monday-based 6x7 month grid', () => {
    const grid = monthGrid(new Date(2026, 11, 15), 1) // December 2026, 1st is a Tuesday
    expect(grid).toHaveLength(6)
    expect(grid[0]![0]!.getDate()).toBe(30) // Mon 30 Nov
    expect(grid[0]![1]!.getDate()).toBe(1)
  })

  it('computes visible ranges', () => {
    const week = visibleRange(new Date(2026, 11, 12), 'week', 1)
    expect(week.start.getDay()).toBe(1)
    expect((week.end.getTime() - week.start.getTime()) / 86_400_000).toBeCloseTo(7, 0)
  })

  it('spreads multi-day events and sorts all-day first', () => {
    const events = placeEvents([
      { id: 'a', title: 'Trip', start: new Date(2026, 11, 10), end: new Date(2026, 11, 13), allDay: true },
      { id: 'b', title: 'Call', start: new Date(2026, 11, 11, 9), end: new Date(2026, 11, 11, 10), allDay: false },
    ])
    expect(eventsOnDay(events, new Date(2026, 11, 11)).map((e) => e.id)).toEqual(['a', 'b'])
    expect(eventsOnDay(events, new Date(2026, 11, 13))).toHaveLength(0) // end is exclusive
  })

  it('places overlapping events in columns', () => {
    const day = new Date(2026, 11, 11)
    const events = placeEvents([
      { id: 'a', title: 'A', start: new Date(2026, 11, 11, 9), end: new Date(2026, 11, 11, 11), allDay: false },
      { id: 'b', title: 'B', start: new Date(2026, 11, 11, 10), end: new Date(2026, 11, 11, 12), allDay: false },
      { id: 'c', title: 'C', start: new Date(2026, 11, 11, 14), end: new Date(2026, 11, 11, 15), allDay: false },
    ])
    const layout = layoutDay(events, day, 8, 18)
    const byId = Object.fromEntries(layout.map((l) => [l.event.id, l]))
    expect([byId.a!.column, byId.b!.column, byId.a!.columns]).toEqual([0, 1, 2])
    expect(byId.c!.columns).toBe(1)
    expect(byId.a!.top).toBeCloseTo(0.1)
  })
})

describe('CalendarView', () => {
  const events = [
    { id: 'e1', title: 'Dentist', start: new Date(2026, 11, 10, 10), end: new Date(2026, 11, 10, 11), allDay: false, color: '#e53935' },
    { id: 'e2', title: 'Holiday', start: new Date(2026, 11, 24), end: new Date(2026, 11, 27), allDay: true },
  ]

  it('renders month view, emits range and event clicks', async () => {
    const w = mount(CalendarView, { global, props: { events, modelValue: new Date(2026, 11, 1), locale: 'en' } })
    expect(w.get('[data-testid="cal-title"]').text()).toBe('December 2026')
    expect(w.emitted('rangeChange')![0]![0]).toMatchObject({ view: 'month' })
    expect(w.findAll('.cal__chip').filter((c) => c.text().includes('Holiday'))).toHaveLength(3)
    await w.findAll('.cal__chip').find((c) => c.text().includes('Dentist'))!.trigger('click')
    expect((w.emitted('eventClick')![0]![0] as { id: string }).id).toBe('e1')
  })

  it('navigates months', async () => {
    const w = mount(CalendarView, { global, props: { events, modelValue: new Date(2026, 11, 1), locale: 'en' } })
    await w.get('[data-testid="cal-next"]').trigger('click')
    expect((w.emitted('update:modelValue')!.at(-1)![0] as Date).getMonth()).toBe(0)
  })

  it('renders week and agenda views', () => {
    const week = mount(CalendarView, { global, props: { events, modelValue: new Date(2026, 11, 10), view: 'week', locale: 'en' } })
    expect(week.findAll('.cal__block')).toHaveLength(1)
    const agenda = mount(CalendarView, { global, props: { events, modelValue: new Date(2026, 11, 9), view: 'agenda', locale: 'en' } })
    expect(agenda.text()).toContain('Dentist')
  })
})

describe('TodoList', () => {
  const items: TodoEntry[] = [
    { id: '1', summary: 'Later', status: 'needs_action', due: '2026-12-20' },
    { id: '2', summary: 'Late', status: 'needs_action', due: '2026-12-01' },
    { id: '3', summary: 'Undated', status: 'needs_action' },
    { id: '4', summary: 'Done', status: 'completed' },
  ]

  it('sorts open items by due date and flags overdue', () => {
    const w = mount(TodoList, { global, props: { items, today: new Date(2026, 11, 12), locale: 'en' } })
    const texts = w.get('[data-testid="todo-open"]').findAll('.todo__text').map((n) => n.text())
    expect(texts).toEqual(['Late', 'Later', 'Undated'])
    expect(w.text()).toContain('Overdue')
    expect(w.find('[data-testid="todo-done"]').exists()).toBe(false)
  })

  it('emits add with trimmed summary and due date', async () => {
    const w = mount(TodoList, { global, props: { items: [] } })
    await w.get('[data-testid="todo-input"] input').setValue('  Milk  ')
    await w.get('[data-testid="todo-due"]').setValue('2026-12-24')
    await w.get('form').trigger('submit')
    expect(w.emitted('add')![0]).toEqual([{ summary: 'Milk', due: '2026-12-24' }])
  })

  it('emits toggle and hides inputs when readonly', async () => {
    const w = mount(TodoList, { global, props: { items, readonly: false } })
    await w.get('[data-testid="todo-open"] input[type="checkbox"]').setValue(true)
    expect((w.emitted('toggle')![0]![0] as TodoEntry).id).toBe('2')
    const ro = mount(TodoList, { global, props: { items, readonly: true } })
    expect(ro.find('form').exists()).toBe(false)
  })
})

describe('PlantCard', () => {
  const plant: PlantInfo = {
    name: 'Ficus',
    health: 'thirsty',
    moistureMin: 20,
    moistureMax: 60,
    wateringIntervalDays: 7,
    daysUntilWatering: -2,
    light: 'bright',
    sensor: { moisture: 12 },
  }

  it('shows health, moisture and overdue schedule', () => {
    const w = mount(PlantCard, { global, props: { plant } })
    expect(w.get('[data-testid="plant-health"]').text()).toBe('Thirsty')
    expect(w.get('[role="meter"]').attributes('aria-valuenow')).toBe('12')
    expect(w.text()).toContain('2 d overdue')
  })

  it('emits care actions and hides them when readonly', async () => {
    const w = mount(PlantCard, { global, props: { plant } })
    await w.get('[data-testid="plant-water"]').trigger('click')
    expect(w.emitted('water')).toHaveLength(1)
    const ro = mount(PlantCard, { global, props: { plant, readonly: true } })
    expect(ro.find('[data-testid="plant-water"]').exists()).toBe(false)
  })
})

describe('Weather', () => {
  const weather: WeatherData = {
    location: 'Zürich',
    condition: 'rainy',
    temperature: 4.3,
    humidity: 81,
    windSpeed: 12,
    windBearing: 225,
    daily: [
      { datetime: '2026-12-13T12:00:00Z', condition: 'snowy', temperature: 2, templow: -3, precipitationProbability: 70 },
      { datetime: '2026-12-14T12:00:00Z', condition: 'sunny', temperature: 8, templow: 1 },
    ],
    hourly: [{ datetime: '2026-12-12T10:00:00Z', condition: 'rainy', temperature: 4, precipitationProbability: 60 }],
  }

  it('renders current conditions and forecasts', () => {
    const w = mount(WeatherCard, { global, props: { weather, locale: 'en', conditionLabels: { rainy: 'Regen' } } })
    expect(w.get('[data-testid="weather-temp"]').text()).toContain('4.3°')
    expect(w.text()).toContain('Regen')
    expect(w.text()).toContain('SW')
    expect(w.findAll('.weather__day')).toHaveLength(2)
    expect(w.findAll('.weather__hour')).toHaveLength(1)
  })

  it('maps conditions to Material Design icons', () => {
    const storm = mount(WeatherIcon, { props: { condition: 'lightning-rainy', label: 'Gewitter' } })
    expect(storm.classes()).toContain('mdi-weather-lightning-rainy')
    expect(storm.attributes('aria-label')).toBe('Gewitter')
    const unknown = mount(WeatherIcon, { props: { condition: null } })
    expect(unknown.classes()).toContain('mdi-alert-circle-outline')
  })
})
