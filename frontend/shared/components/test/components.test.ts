import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { nextTick } from 'vue'
import ActivityGrid from '../src/components/ActivityGrid.vue'
import CircularRangeSlider from '../src/components/CircularRangeSlider.vue'
import DigitalDigit from '../src/components/DigitalDigit.vue'
import EnergyFlow from '../src/components/EnergyFlow.vue'
import LinearGauge from '../src/components/LinearGauge.vue'
import MatrixHeatmap from '../src/components/MatrixHeatmap.vue'
import ProcessSymbol from '../src/components/ProcessSymbol.vue'
import RadialGauge from '../src/components/RadialGauge.vue'
import RealtimeTrend from '../src/components/RealtimeTrend.vue'
import RotaryKnob from '../src/components/RotaryKnob.vue'
import StackLight from '../src/components/StackLight.vue'
import StateOfCharge from '../src/components/StateOfCharge.vue'
import StatusLed from '../src/components/StatusLed.vue'
import TankLevel from '../src/components/TankLevel.vue'
import ThermometerGauge from '../src/components/ThermometerGauge.vue'

describe('RadialGauge', () => {
  it('exposes meter semantics and formatted value', () => {
    const w = mount(RadialGauge, { props: { value: 42.25, unit: 'kW', label: 'Power', decimals: 1 } })
    const meter = w.get('[role="meter"]')
    expect(meter.attributes('aria-valuenow')).toBe('42.25')
    expect(meter.attributes('aria-valuetext')).toBe('42.3 kW')
  })

  it('clamps the value arc to the configured range', () => {
    const w = mount(RadialGauge, { props: { value: 500, max: 100 } })
    expect(w.get('.radial-gauge__value').attributes('d')).toBe(w.get('.radial-gauge__track').attributes('d'))
  })
})

describe('DigitalDigit', () => {
  it('renders one cell per digit', () => {
    const w = mount(DigitalDigit, { props: { value: 12.5, digits: 4, decimals: 1 } })
    expect(w.findAll('svg > g')).toHaveLength(4)
    expect(w.get('[role="img"]').attributes('aria-label')).toBe('12.5')
  })
})

describe('StateOfCharge', () => {
  it.each([
    [80, 'success'],
    [15, 'warning'],
    [5, 'error'],
  ])('uses level color for %i %%', (value, color) => {
    const w = mount(StateOfCharge, { props: { value } })
    expect(w.get('.soc__fill').attributes('fill')).toContain(color)
  })

  it('shows the charging indicator', () => {
    const w = mount(StateOfCharge, { props: { value: 50, charging: true } })
    expect(w.find('.soc__charging').exists()).toBe(true)
    expect(w.get('[role="meter"]').attributes('aria-valuetext')).toContain('charging')
  })
})

describe('LinearGauge', () => {
  it('renders target marker and bar width', () => {
    const w = mount(LinearGauge, { props: { value: 25, target: 50 } })
    expect(w.get('.linear-gauge__bar').attributes('style')).toContain('width: 25%')
    expect(w.get('.linear-gauge__target').attributes('style')).toContain('left: 50%')
  })
})

describe('TankLevel', () => {
  it('signals high alarm', () => {
    const w = mount(TankLevel, { props: { value: 95, highAlarm: 90, capacity: 1000 } })
    expect(w.get('[role="meter"]').attributes('aria-valuetext')).toContain('high alarm')
    expect(w.text()).toContain('950 / 1000 L')
  })
})

describe('ThermometerGauge', () => {
  it('tracks extremes', async () => {
    const w = mount(ThermometerGauge, { props: { value: 20, trackExtremes: true } })
    await w.setProps({ value: 30 })
    await w.setProps({ value: 10 })
    const events = w.emitted('extremes')!
    expect(events.at(-1)).toEqual([{ min: 10, max: 30 }])
  })
})

describe('StatusLed / StackLight', () => {
  it('applies blink class', () => {
    const w = mount(StatusLed, { props: { state: 'error', blink: 'fast', label: 'Pump' } })
    expect(w.get('.status-led__lamp').classes()).toContain('status-led__lamp--blink-fast')
    expect(w.get('[role="status"]').attributes('aria-label')).toBe('Pump: error')
  })

  it('does not blink when off', () => {
    const w = mount(StatusLed, { props: { state: 'off', blink: 'slow' } })
    expect(w.get('.status-led__lamp').classes()).not.toContain('status-led__lamp--blink-slow')
  })

  it('renders all stack light layers', () => {
    const w = mount(StackLight, {
      props: { layers: [{ color: 'red', state: 'blink', label: 'Alarm' }, { color: 'green', state: 'on' }] },
    })
    expect(w.findAll('.stack-light__layer')).toHaveLength(2)
    expect(w.get('[role="status"]').attributes('aria-label')).toContain('Alarm: blink')
  })
})

describe('RotaryKnob', () => {
  it('supports keyboard interaction and respects bounds', async () => {
    const w = mount(RotaryKnob, { props: { modelValue: 98, max: 100, step: 1 } })
    const slider = w.get('[role="slider"]')
    await slider.trigger('keydown', { key: 'ArrowUp' })
    await slider.trigger('keydown', { key: 'ArrowUp' })
    await slider.trigger('keydown', { key: 'ArrowUp' })
    expect(w.emitted('update:modelValue')!.map((e) => e[0])).toEqual([99, 100])
    await slider.trigger('keydown', { key: 'Home' })
    expect(w.emitted('update:modelValue')!.at(-1)).toEqual([0])
  })

  it('ignores input when disabled', async () => {
    const w = mount(RotaryKnob, { props: { modelValue: 10, disabled: true } })
    await w.get('[role="slider"]').trigger('keydown', { key: 'End' })
    expect(w.emitted('update:modelValue')).toBeUndefined()
  })
})

describe('CircularRangeSlider', () => {
  it('prevents handles from crossing', async () => {
    const w = mount(CircularRangeSlider, { props: { modelValue: [10, 12] as [number, number], minRange: 2 } })
    const [start] = w.findAll('[role="slider"]')
    await start!.trigger('keydown', { key: 'ArrowUp' })
    expect(w.emitted('update:modelValue')).toBeUndefined()
    await start!.trigger('keydown', { key: 'Home' })
    expect(w.emitted('update:modelValue')!.at(-1)).toEqual([[0, 12]])
  })
})

describe('RealtimeTrend', () => {
  it('limits points to capacity and shows last value', () => {
    const w = mount(RealtimeTrend, {
      props: { series: [{ name: 'A', values: [1, 2, 3, 4, 5] }], capacity: 3, unit: 'kW' },
    })
    expect(w.get('polyline').attributes('points')!.split(' ')).toHaveLength(3)
    expect(w.text()).toContain('5.0 kW')
  })
})

describe('EnergyFlow', () => {
  it('animates only active flows in the right direction', () => {
    const w = mount(EnergyFlow, { props: { pv: 5, grid: -2, battery: 0, load: 3 } })
    // battery idle => 3 animated lines (pv, grid, load)
    expect(w.findAll('.energy-flow__arrow')).toHaveLength(3)
    expect(w.get('figure').attributes('aria-label')).toContain('grid -2.0 kW')
  })
})

describe('MatrixHeatmap', () => {
  it('emits cell clicks with coordinates', async () => {
    const w = mount(MatrixHeatmap, { props: { data: [[1, 2], [3, 4]] } })
    const cells = w.findAll('[role="gridcell"]')
    expect(cells).toHaveLength(4)
    await cells[3]!.trigger('click')
    expect(w.emitted('cellClick')![0]).toEqual([{ row: 1, column: 1, value: 4 }])
  })
})

describe('ProcessSymbol', () => {
  it('reports state', async () => {
    const w = mount(ProcessSymbol, { props: { kind: 'pump', active: true, label: 'P-101' } })
    expect(w.get('figure').attributes('aria-label')).toBe('P-101: running')
    await w.setProps({ fault: true })
    await nextTick()
    expect(w.get('figure').classes()).toContain('process-symbol--fault')
  })
})

describe('ActivityGrid', () => {
  it('renders one cell per day in range and sums totals', () => {
    const data = Array.from({ length: 14 }, (_, i) => ({ date: `2026-03-${String(i + 1).padStart(2, '0')}`, count: i }))
    const w = mount(ActivityGrid, { props: { data, unit: 'deploys' } })
    expect(w.findAll('.activity-grid__cell')).toHaveLength(14)
    expect(w.text()).toContain('91 deploys')
  })
})
