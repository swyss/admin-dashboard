import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import BucketList from '../src/components/BucketList.vue'
import DateCountdownList from '../src/components/DateCountdownList.vue'
import ExpenseSplit from '../src/components/ExpenseSplit.vue'
import MoodTracker from '../src/components/MoodTracker.vue'
import NoteBoard from '../src/components/NoteBoard.vue'
import TogetherCounter from '../src/components/TogetherCounter.vue'

const global = { plugins: [createVuetify({ components })] }

describe('TogetherCounter', () => {
  it('counts days, years and months', () => {
    const w = mount(TogetherCounter, { props: { partnerA: 'A', partnerB: 'B', since: '2020-06-15', today: '2026-12-20', locale: 'en' } })
    expect(w.get('[data-testid="together-days"]').text()).toContain('2,379')
    expect(w.text()).toContain('6 years, 6 months')
    expect(w.text()).toContain('in 177 days')
    expect(w.text()).toContain('3,000 days')
  })
})

describe('DateCountdownList', () => {
  it('describes relative days and emits removal', async () => {
    const items = [
      { id: 1, title: 'Jahrestag', kind: 'anniversary' as const, nextDate: '2026-12-20', daysUntil: 0, years: 7 },
      { id: 2, title: 'Reise', kind: 'trip' as const, nextDate: '2026-12-31', daysUntil: 11 },
    ]
    const w = mount(DateCountdownList, { props: { items, removable: true } })
    expect(w.get('[data-testid="countdown-1"]').text()).toBe('Today')
    expect(w.get('[data-testid="countdown-2"]').text()).toBe('in 11 days')
    await w.findAll('.countdown__remove')[1]!.trigger('click')
    expect(w.emitted('remove')).toEqual([[2]])
  })
})

describe('MoodTracker', () => {
  it('shows cells per day and emits check-ins', async () => {
    const entries = [
      { partner: 'a' as const, date: '2026-12-20', mood: 4 },
      { partner: 'a' as const, date: '2026-12-19', mood: 2 },
    ]
    const w = mount(MoodTracker, { props: { entries, partnerA: 'Alex', partnerB: 'Sam', days: 7, today: '2026-12-20', editable: true, locale: 'en' } })
    expect(w.findAll('.mood__cells')[0]!.findAll('.mood__cell')).toHaveLength(7)
    expect(w.text()).toContain('Average 3.0 / 5')
    expect(w.get('[data-testid="mood-a-4"]').attributes('aria-pressed')).toBe('true')
    await w.get('[data-testid="mood-b-5"]').trigger('click')
    expect(w.emitted('checkIn')).toEqual([['b', 5]])
  })
})

describe('ExpenseSplit', () => {
  it('computes who owes whom in cents', () => {
    const expenses = [
      { id: 1, title: 'Einkauf', amount: 100, paidBy: 'a' as const, shareA: 50, date: '2026-12-01' },
      { id: 2, title: 'Kino', amount: 30, paidBy: 'b' as const, shareA: 100, date: '2026-12-02' },
      { id: 3, title: 'Alt', amount: 999, paidBy: 'b' as const, shareA: 50, date: '2026-11-01', settled: true },
    ]
    const w = mount(ExpenseSplit, { global, props: { expenses, partnerA: 'Alex', partnerB: 'Sam', locale: 'de-CH', editable: true } })
    expect(w.get('[data-testid="expense-balance"]').text().replace(/\s/g, ' ')).toBe('Sam owes Alex CHF 20.00')
    expect(w.findAll('.expense__row')).toHaveLength(2)
    expect(w.find('[data-testid="expense-settle"]').exists()).toBe(true)
  })
})

describe('NoteBoard / BucketList', () => {
  it('adds and pins notes', async () => {
    const notes = [{ id: 1, text: 'Hallo', author: 'Alex', color: 'yellow' as const, pinned: false, createdAt: '2026-12-01T10:00:00Z' }]
    const w = mount(NoteBoard, { global, props: { notes, editable: true } })
    await w.get('[data-testid="note-input"]').setValue('  Neu  ')
    await w.get('form').trigger('submit')
    expect(w.emitted('add')).toEqual([[{ text: 'Neu', color: 'yellow' }]])
    await w.get('.board__icon').trigger('click')
    expect(w.emitted('pin')).toEqual([[1, true]])
  })

  it('filters, toggles and adds ideas', async () => {
    const items = [
      { id: 1, title: 'Kochkurs', category: 'experience', cost: 2, done: false },
      { id: 2, title: 'Picknick', category: 'date', cost: 0, done: true },
    ]
    const w = mount(BucketList, { global, props: { items, editable: true } })
    expect(w.text()).toContain('1 / 2 done')
    await w.findAll('.bucket__chip')[1]!.trigger('click')
    expect(w.findAll('.bucket__row')).toHaveLength(1)
    await w.get('[data-testid="bucket-toggle-2"]').trigger('change')
    expect(w.emitted('toggle')).toEqual([[2, false]])
    await w.get('[data-testid="bucket-input"]').setValue('Museum')
    await w.get('form').trigger('submit')
    expect(w.emitted('add')).toEqual([[{ title: 'Museum', category: 'date', cost: 1 }]])
  })
})
