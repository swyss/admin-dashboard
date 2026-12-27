import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { nextTick } from 'vue'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import DueTodoList from '../src/components/DueTodoList.vue'
import EventCard from '../src/components/EventCard.vue'
import EventEditor from '../src/components/EventEditor.vue'
import MiniCalendar from '../src/components/MiniCalendar.vue'
import PlannerAgenda from '../src/components/PlannerAgenda.vue'
import PlannerCalendar from '../src/components/PlannerCalendar.vue'
import PlannerMonth from '../src/components/PlannerMonth.vue'
import PlannerTimeGrid from '../src/components/PlannerTimeGrid.vue'
import RecurrencePicker from '../src/components/RecurrencePicker.vue'
import TodoQuickAdd from '../src/components/TodoQuickAdd.vue'
import type { PlannerEvent, PlannerEventDraft, PlannerTodo } from '../src/types'
import {
  describeRecurrence,
  draftFromEvent,
  draftToPayload,
  groupTodos,
  newDraft,
  parseMoment,
  planRange,
  toOffsetIso,
  validateDraft,
} from '../src/utils/planner'

const global = { plugins: [createVuetify({ components })] }
// Wednesday, 13 January 2027, 10:00 local time
const NOW = new Date(2027, 0, 13, 10, 0)
const iso = (d: number, h: number, m = 0) => toOffsetIso(new Date(2027, 0, d, h, m))

const events: PlannerEvent[] = [
  { id: 'a', title: 'Zahnarzt', start: iso(13, 9), end: iso(13, 10), allDay: false, location: 'Praxis' },
  { id: 'b', title: 'Team', start: iso(13, 9, 30), end: iso(13, 11), allDay: false, recurring: true, color: '#43a047' },
  { id: 'c', title: 'Skiferien', start: '2027-01-15', end: '2027-01-18', allDay: true, color: '#8e24aa' },
  { id: 'd', title: 'Spät', start: iso(14, 23), end: iso(14, 23, 30), allDay: false, readonly: true },
]
const todos: PlannerTodo[] = [
  { id: 't1', text: 'Steuern', done: false, due: '2027-01-10', priority: 'high', listTitle: 'Admin' },
  { id: 't2', text: 'Velo', done: false, due: '2027-01-13' },
  { id: 't3', text: 'Fenster', done: true, due: '2027-01-13' },
  { id: 't4', text: 'Ferien packen', done: false, due: '2027-01-14', priority: 'low' },
]

// -----------------------------------------------------------------------------
// Helpers
// -----------------------------------------------------------------------------
describe('planner helpers', () => {
  it('parses date-only values as local midnight and formats offsets', () => {
    const d = parseMoment('2027-03-28')
    expect([d.getFullYear(), d.getMonth(), d.getDate(), d.getHours()]).toEqual([2027, 2, 28, 0])
    expect(toOffsetIso(new Date(2027, 0, 5, 18, 0))).toMatch(/^2027-01-05T18:00:00[+-]\d{2}:\d{2}$/)
  })

  it('computes ranges for all views', () => {
    expect(planRange(NOW, 'day', 1)).toEqual({ start: new Date(2027, 0, 13), end: new Date(2027, 0, 14) })
    expect(planRange(NOW, 'week', 1).start).toEqual(new Date(2027, 0, 11))
    expect(planRange(NOW, 'month', 1)).toEqual({ start: new Date(2026, 11, 28), end: new Date(2027, 1, 8) })
    expect(planRange(NOW, 'agenda', 1, 7).end).toEqual(new Date(2027, 0, 20))
  })

  it('round-trips drafts with inclusive all-day end', () => {
    const allDay = draftFromEvent({ ...events[2]!, repeat: { freq: 'yearly', interval: 1 } })
    expect(allDay.endDate).toBe('2027-01-17')
    const payload = draftToPayload(allDay)
    expect(payload).toMatchObject({ allDay: true, start: '2027-01-15', end: '2027-01-18', color: '#8e24aa' })
    expect(payload.repeat).toEqual({ freq: 'yearly', interval: 1, until: null, count: null, weekdays: null })

    const timed = newDraft(new Date(2027, 0, 13, 9, 7))
    expect([timed.startTime, timed.endTime, timed.allDay]).toEqual(['09:00', '10:00', false])
    expect(draftToPayload({ ...timed, title: ' X ' }).start).toBe(iso(13, 9))
  })

  it('validates drafts', () => {
    const ok: PlannerEventDraft = { ...newDraft(NOW), title: 'A' }
    expect(validateDraft(ok)).toBeNull()
    expect(validateDraft({ ...ok, title: ' ' })).toBe('title')
    expect(validateDraft({ ...ok, startDate: '2027-02-30' })).toBe('date')
    expect(validateDraft({ ...ok, endTime: '09:00' })).toBe('order')
    expect(validateDraft({ ...ok, startTime: '25:00' })).toBe('time')
    expect(validateDraft({ ...ok, allDay: true, endDate: '2027-01-12' })).toBe('order')
    expect(validateDraft({ ...ok, repeat: { freq: 'daily', interval: 1, until: '2027-01-01' } })).toBe('until')
    expect(validateDraft({ ...ok, repeat: { freq: 'weekly', interval: 1, weekdays: [] } })).toBe('weekdays')
  })

  it('groups todos and describes recurrences', () => {
    const g = groupTodos(todos, NOW)
    expect(g.overdue.map((t) => t.id)).toEqual(['t1'])
    expect(g.today.map((t) => t.id)).toEqual(['t2'])
    expect(g.upcoming.map((t) => t.id)).toEqual(['t4'])
    expect(g.done.map((t) => t.id)).toEqual(['t3'])
    expect(describeRecurrence({ freq: 'weekly', interval: 2, weekdays: ['WE', 'MO'], count: 5 }, 'en')).toBe('every 2 weeks on Mon, Wed 5 times')
    expect(describeRecurrence({ freq: 'monthly', interval: 1, until: '2027-06-30' }, 'en')).toBe('monthly until Jun 30, 2027')
  })
})

// -----------------------------------------------------------------------------
// Views
// -----------------------------------------------------------------------------
describe('PlannerMonth', () => {
  it('shows events, todos and overflow per day', async () => {
    const w = mount(PlannerMonth, { props: { events, todos, focus: NOW, now: NOW, locale: 'en', maxItemsPerDay: 3 } })
    const day = w.get('[data-date="2027-01-13"]')
    expect(day.classes()).toContain('pm__cell--today')
    // 2 events + 1 of 2 todos, 1 hidden
    expect(day.findAll('[data-testid="planner-event"]').map((e) => e.text())).toEqual([expect.stringContaining('Zahnarzt'), expect.stringContaining('Team')])
    expect(day.findAll('[data-testid="planner-todo"]')).toHaveLength(1)
    expect(day.get('.pm__more').text()).toBe('+1')
    // Multi-day all-day event on each day, exclusive end
    expect(w.get('[data-date="2027-01-17"]').text()).toContain('Skiferien')
    expect(w.get('[data-date="2027-01-18"]').text()).not.toContain('Skiferien')

    await day.get('[data-testid="planner-todo"]').setValue(true)
    expect(w.emitted('todoToggle')?.[0]).toEqual([todos[1], true])
    await day.get('[data-testid="planner-event"]').trigger('click')
    expect((w.emitted('eventClick')?.[0]?.[0] as PlannerEvent).id).toBe('a')
    await day.trigger('click')
    expect(w.emitted('slotClick')?.[0]).toEqual([new Date(2027, 0, 13), true])
    await day.get('.pm__daynum').trigger('click')
    expect(w.emitted('dateClick')).toHaveLength(1)
  })

  it('blocks editing when read-only', async () => {
    const w = mount(PlannerMonth, { props: { events, todos, focus: NOW, now: NOW, readonly: true } })
    await w.get('[data-date="2027-01-13"]').trigger('click')
    expect(w.emitted('slotClick')).toBeUndefined()
    expect(w.get('[data-testid="planner-todo"]').attributes('disabled')).toBeDefined()
  })
})

describe('PlannerTimeGrid', () => {
  it('lays out overlapping events and lists events outside visible hours', async () => {
    const w = mount(PlannerTimeGrid, { props: { events, todos, start: new Date(2027, 0, 11), days: 7, now: NOW, dayStartHour: 7, dayEndHour: 22 } })
    const col = w.get('.ptg__col[data-date="2027-01-13"]')
    const blocks = col.findAll('.ptg__block')
    expect(blocks).toHaveLength(2)
    expect(blocks.map((b) => b.attributes('style'))).toEqual([expect.stringContaining('width: 50%'), expect.stringContaining('left: 50%')])
    expect(col.find('.ptg__now').exists()).toBe(true)
    // 23:00 event is outside 7-22 → shown in the all-day row
    expect(w.findAll('.ptg__allday')[3]!.text()).toContain('Spät')
    expect(w.findAll('.ptg__allday')[2]!.findAll('[data-testid="planner-todo"]')).toHaveLength(2)

    // Click at 25 % of the column height → 7 + 15 * 0.25 = 10:45, snapped to 10:30
    const el = col.element as HTMLElement
    el.getBoundingClientRect = () => ({ top: 0, height: 600, left: 0, width: 100, right: 100, bottom: 600, x: 0, y: 0, toJSON: () => ({}) })
    await col.trigger('click', { clientY: 150 })
    expect(w.emitted('slotClick')?.[0]).toEqual([new Date(2027, 0, 13, 10, 30), false])
  })

  it('renders a single day', () => {
    const w = mount(PlannerTimeGrid, { props: { events, start: NOW, days: 1, locale: 'en' } })
    expect(w.findAll('.ptg__col')).toHaveLength(1)
    expect(w.get('.ptg__block').text()).toContain('Praxis')
  })
})

describe('PlannerAgenda', () => {
  it('lists days with entries only', async () => {
    const w = mount(PlannerAgenda, { props: { events, todos, start: new Date(2027, 0, 13), days: 7, now: NOW, locale: 'en' } })
    expect(w.findAll('.pa__day').map((d) => d.attributes('data-date'))).toEqual(['2027-01-13', '2027-01-14', '2027-01-15', '2027-01-16', '2027-01-17'])
    expect(w.get('[data-date="2027-01-15"] .pa__time').text()).toBe('Jan 15 – Jan 17')
    expect(mount(PlannerAgenda, { props: { events: [], start: NOW } }).text()).toContain('Nothing planned')
  })
})

describe('PlannerCalendar', () => {
  it('switches views, navigates and opens a day', async () => {
    const w = mount(PlannerCalendar, { global, props: { events, todos, now: NOW, modelValue: NOW, view: 'month', locale: 'en' } })
    expect(w.get('[data-testid="planner-title"]').text()).toBe('January 2027')
    expect(w.emitted('rangeChange')?.[0]?.[0]).toMatchObject({ view: 'month', start: new Date(2026, 11, 28) })
    await w.get('[data-testid="planner-next"]').trigger('click')
    expect(w.emitted('update:modelValue')?.[0]?.[0]).toEqual(new Date(2027, 1, 1))

    await w.setProps({ modelValue: new Date(NOW), view: 'week' })
    expect(w.findComponent(PlannerTimeGrid).props('days')).toBe(7)
    expect(w.get('[data-testid="planner-title"]').text()).toBe('Jan 11 – Jan 17 2027')

    await w.findComponent(PlannerTimeGrid).vm.$emit('dateClick', new Date(2027, 0, 14))
    expect(w.emitted('update:view')?.at(-1)).toEqual(['day'])
    await w.findComponent(PlannerTimeGrid).vm.$emit('slotClick', new Date(2027, 0, 14, 8), false)
    expect(w.emitted('create')?.[0]).toEqual([new Date(2027, 0, 14, 8), false])
  })
})

// -----------------------------------------------------------------------------
// Side components
// -----------------------------------------------------------------------------
describe('MiniCalendar', () => {
  it('marks days and selects with the keyboard', async () => {
    const w = mount(MiniCalendar, { global, props: { modelValue: NOW, now: NOW, eventDays: ['2027-01-15'], todoDays: ['2027-01-15', '2027-01-20'] } })
    expect(w.findAll('[data-date="2027-01-15"] .mini__mark')).toHaveLength(2)
    expect(w.get('[data-date="2027-01-13"]').attributes('aria-selected')).toBe('true')
    await w.get('[data-date="2027-01-13"]').trigger('keydown', { key: 'ArrowDown' })
    expect(w.emitted('update:modelValue')?.[0]).toEqual([new Date(2027, 0, 20)])
    await w.findAll('button.v-btn')[1]!.trigger('click')
    expect(w.emitted('monthChange')?.[0]).toEqual([new Date(2027, 1, 1)])
  })
})

describe('RecurrencePicker', () => {
  it('creates a weekly rule on the start weekday and changes the end', async () => {
    const w = mount(RecurrencePicker, { global, props: { modelValue: null, startDate: '2027-01-13', locale: 'en' } })
    ;(w.vm as unknown as { freq: string }).freq = 'weekly'
    await nextTick()
    expect(w.emitted('update:modelValue')?.[0]).toEqual([{ freq: 'weekly', interval: 1, until: null, count: null, weekdays: ['WE'] }])
    await w.setProps({ modelValue: { freq: 'weekly', interval: 1, weekdays: ['WE'] } })
    ;(w.vm as unknown as { endMode: string }).endMode = 'count'
    await nextTick()
    expect(w.emitted('update:modelValue')?.at(-1)).toEqual([{ freq: 'weekly', interval: 1, weekdays: ['WE'], until: null, count: 10 }])
    await w.setProps({ modelValue: { freq: 'weekly', interval: 1, weekdays: ['WE'], count: 10 } })
    expect(w.get('[data-testid="recurrence-summary"]').text()).toBe('weekly on Wed 10 times')
  })
})

describe('EventEditor', () => {
  it('keeps the duration when the start moves and submits a payload', async () => {
    const draft: PlannerEventDraft = { ...newDraft(new Date(2027, 0, 13, 9)), title: 'Coiffeur', endTime: '10:30' }
    const w = mount(EventEditor, { global, props: { modelValue: draft, 'onUpdate:modelValue': (v: PlannerEventDraft) => w.setProps({ modelValue: v }) } })
    await w.setProps({ modelValue: { ...w.props('modelValue'), startTime: '14:00' } })
    await nextTick()
    expect(w.props('modelValue')).toMatchObject({ startTime: '14:00', endTime: '15:30', endDate: '2027-01-13' })
    await w.get('form').trigger('submit')
    expect(w.emitted('submit')?.[0]?.[0]).toMatchObject({ title: 'Coiffeur', start: iso(13, 14), end: iso(13, 15, 30), allDay: false })
  })

  it('shows validation errors and blocks submit', async () => {
    const draft: PlannerEventDraft = { ...newDraft(new Date(2027, 0, 13, 9)), title: 'X', endTime: '08:00' }
    const w = mount(EventEditor, { global, props: { modelValue: draft, canDelete: true } })
    expect(w.get('[data-testid="event-error"]').text()).toBe('The end must be after the start.')
    await w.get('form').trigger('submit')
    expect(w.emitted('submit')).toBeUndefined()
    await w.get('[data-testid="event-delete"]').trigger('click')
    expect(w.emitted('delete')).toHaveLength(1)
  })
})

describe('EventCard', () => {
  it('shows details and hides actions for read-only events', async () => {
    const w = mount(EventCard, { global, props: { event: events[0]!, canEdit: true, locale: 'en', sourceName: 'Termine' } })
    expect(w.text()).toContain('Wednesday, January 13, 2027 · 09:00 AM – 10:00 AM')
    expect(w.text()).toContain('Praxis')
    await w.get('[data-testid="event-card-edit"]').trigger('click')
    expect(w.emitted('edit')).toHaveLength(1)
    const ro = mount(EventCard, { global, props: { event: events[3]!, canEdit: true } })
    expect(ro.find('[data-testid="event-card-edit"]').exists()).toBe(false)
    const multi = mount(EventCard, { global, props: { event: events[2]!, locale: 'en' } })
    expect(multi.text()).toContain('Friday, January 15, 2027 – Sunday, January 17, 2027')
  })
})

describe('DueTodoList', () => {
  it('groups todos and emits toggles', async () => {
    const w = mount(DueTodoList, { global, props: { todos, now: NOW, locale: 'en', pending: ['t4'] } })
    expect(w.get('[data-testid="due-overdue"]').text()).toContain('3 days ago')
    expect(w.get('[data-testid="due-today"]').text()).toContain('Velo')
    expect(w.find('[data-testid="due-done"]').exists()).toBe(false)
    await w.get('[data-testid="due-today"] input').setValue(true)
    expect(w.emitted('toggle')?.[0]).toEqual([todos[1], true])
    expect(w.get('[data-testid="due-upcoming"] input').attributes('disabled')).toBeDefined()
  })
})

describe('TodoQuickAdd', () => {
  it('submits text, due date and list', async () => {
    const lists = [
      { value: 'haushalt', title: 'Haushalt' },
      { value: 'arbeit', title: 'Arbeit' },
    ]
    const w = mount(TodoQuickAdd, { global, props: { lists, due: '2027-01-13' } })
    await w.get('form').trigger('submit')
    expect(w.emitted('add')).toBeUndefined()
    await w.get('[data-testid="todo-quick-text"] input').setValue('  Milch kaufen ')
    await w.get('form').trigger('submit')
    expect(w.emitted('add')?.[0]).toEqual([{ text: 'Milch kaufen', due: '2027-01-13', list: 'haushalt' }])
    expect((w.get('[data-testid="todo-quick-text"] input').element as HTMLInputElement).value).toBe('')
  })
})
