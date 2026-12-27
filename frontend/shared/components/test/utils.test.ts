import { describe, expect, it } from 'vitest'
import { buildCalendar, levelFor } from '../src/utils/calendar'
import { COLOR_SCALES, interpolateColor, resolveColor, zoneColor } from '../src/utils/color'
import { angleFromPoint, clamp, describeArc, linearTicks, snapToStep, toFraction } from '../src/utils/math'
import { encodeDisplay, formatForDisplay } from '../src/utils/seven-segment'

describe('math', () => {
  it('clamps and handles NaN', () => {
    expect(clamp(5, 0, 3)).toBe(3)
    expect(clamp(-1, 0, 3)).toBe(0)
    expect(clamp(Number.NaN, 0, 3)).toBe(0)
  })

  it('maps to fraction and guards empty ranges', () => {
    expect(toFraction(50, 0, 200)).toBe(0.25)
    expect(toFraction(10, 5, 5)).toBe(0)
  })

  it('snaps to step without floating point noise', () => {
    expect(snapToStep(0.31, 0, 1, 0.1)).toBe(0.3)
    expect(snapToStep(17, 0, 100, 5)).toBe(15)
    expect(snapToStep(130, 0, 100, 5)).toBe(100)
  })

  it('describes arcs and full circles', () => {
    expect(describeArc(0, 0, 10, 0, 90)).toMatch(/^M 0\.000 -10\.000 A 10 10 0 0 1 10\.000/)
    expect(describeArc(0, 0, 10, 0, 0)).toBe('')
    expect(describeArc(0, 0, 10, 0, 360).match(/A /g)).toHaveLength(2)
  })

  it('computes pointer angles clockwise from 12 o’clock', () => {
    expect(angleFromPoint(0, 0, 0, -1)).toBeCloseTo(0)
    expect(angleFromPoint(0, 0, 1, 0)).toBeCloseTo(90)
    expect(angleFromPoint(0, 0, -1, 0)).toBeCloseTo(270)
  })

  it('creates linear ticks', () => {
    expect(linearTicks(0, 100, 5)).toEqual([0, 25, 50, 75, 100])
  })
})

describe('color', () => {
  it('resolves theme colors and passes CSS colors through', () => {
    expect(resolveColor('primary')).toContain('var(--v-theme-primary')
    expect(resolveColor('#123456')).toBe('#123456')
  })

  it('selects zone colors', () => {
    const zones = [{ from: 0, to: 50, color: 'success' }, { from: 50, to: 100, color: '#f00' }]
    expect(zoneColor(zones, 75, 'primary')).toBe('#f00')
    expect(zoneColor(zones, 150, 'primary')).toContain('primary')
  })

  it('interpolates color stops', () => {
    expect(interpolateColor(COLOR_SCALES['blue-red'], 0)).toBe('rgb(33, 102, 172)')
    expect(interpolateColor(COLOR_SCALES['blue-red'], 1)).toBe('rgb(178, 24, 43)')
  })
})

describe('seven segment', () => {
  it('attaches decimal points to the previous cell', () => {
    const cells = encodeDisplay('12.5')
    expect(cells).toHaveLength(3)
    expect(cells[1]!.dot).toBe(true)
    expect([...cells[0]!.segments].sort().join('')).toBe('bc')
  })

  it('pads values and flags overflow', () => {
    expect(formatForDisplay(3.14159, 5, 2)).toBe('  3.14')
    expect(formatForDisplay(123456, 4, 0)).toBe('   E')
    expect(formatForDisplay(Number.NaN, 3, 0)).toBe('---')
  })
})

describe('calendar', () => {
  it('quantises levels', () => {
    expect(levelFor(0, 10, 5)).toBe(0)
    expect(levelFor(1, 10, 5)).toBe(1)
    expect(levelFor(10, 10, 5)).toBe(4)
  })

  it('aligns weeks to Monday and fills gaps', () => {
    // 2026-01-01 is a Thursday
    const { weeks, max } = buildCalendar(
      [
        { date: '2026-01-01', count: 2 },
        { date: '2026-01-05', count: 4 },
      ],
      5,
      1,
    )
    expect(max).toBe(4)
    expect(weeks[0]![0]!.date).toBe('2025-12-29')
    expect(weeks[0]![0]!.inRange).toBe(false)
    expect(weeks[1]![0]).toMatchObject({ date: '2026-01-05', count: 4, level: 4 })
  })
})

describe('niceScale', () => {
  it('produces round ticks covering the data', async () => {
    const { niceScale } = await import('../src/utils/math')
    expect(niceScale(-0.2, 4.1)).toEqual({ min: -2, max: 6, ticks: [-2, 0, 2, 4, 6] })
    expect(niceScale(0, 100).ticks).toEqual([0, 25, 50, 75, 100])
  })
})
