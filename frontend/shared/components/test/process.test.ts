import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import BatchProgress from '../src/components/BatchProgress.vue'
import ControlValve from '../src/components/ControlValve.vue'
import ConveyorBelt from '../src/components/ConveyorBelt.vue'
import FlowMeter from '../src/components/FlowMeter.vue'
import HeatExchanger from '../src/components/HeatExchanger.vue'
import InterlockList from '../src/components/InterlockList.vue'
import MixerTank from '../src/components/MixerTank.vue'
import MotorDrive from '../src/components/MotorDrive.vue'
import PidFaceplate from '../src/components/PidFaceplate.vue'
import PipeSegment from '../src/components/PipeSegment.vue'
import SequenceSteps from '../src/components/SequenceSteps.vue'
import SiloLevel from '../src/components/SiloLevel.vue'

describe('equipment symbols', () => {
  it('animates the pipe only while flowing', async () => {
    const w = mount(PipeSegment, { props: { flowing: false } })
    expect(w.find('[data-testid="pipe-flow"]').exists()).toBe(false)
    await w.setProps({ flowing: true, orientation: 'vertical', length: 120 })
    expect(w.find('[data-testid="pipe-flow"]').exists()).toBe(true)
    // Vertical pipes swap width and height
    expect(w.get('svg').attributes('height')).toBe('120')
  })

  it('shows valve position, setpoint deviation and mode', () => {
    const w = mount(ControlValve, { props: { position: 140, setpoint: 40, mode: 'manual', locale: 'en' } })
    expect(w.get('[data-testid="valve-position"]').text()).toBe('100 %') // clamped
    expect(w.find('.cvalve__setpoint--dev').exists()).toBe(true)
    expect(w.text()).toContain('Manual')
    expect(mount(ControlValve, { props: { position: 0 } }).classes()).toContain('cvalve--closed')
    expect(mount(ControlValve, { props: { position: 50, fault: true } }).classes()).toContain('cvalve--fault')
  })

  it('spins the motor only when running and flags overload', () => {
    const running = mount(MotorDrive, { props: { state: 'running', speed: 1200, current: 12, ratedCurrent: 10 } })
    expect(running.find('.motor__rotor--spin').exists()).toBe(true)
    expect(running.classes()).toContain('motor--overload')
    const stopped = mount(MotorDrive, { props: { state: 'stopped', speed: 0, labels: { stopped: 'Aus' } } })
    expect(stopped.find('.motor__rotor--spin').exists()).toBe(false)
    expect(stopped.get('[data-testid="motor-state"]').text()).toBe('Aus')
  })

  it('computes the heat exchanger effectiveness', () => {
    const w = mount(HeatExchanger, { props: { hotIn: 80, hotOut: 50, coldIn: 20, coldOut: 50, locale: 'en' } })
    expect(w.get('[data-testid="hx-efficiency"]').text()).toBe('50 %')
    const none = mount(HeatExchanger, { props: { hotIn: 20, hotOut: 20, coldIn: 20, coldOut: 20 } })
    expect(none.get('[data-testid="hx-efficiency"]').text()).toBe('–')
  })

  it('piles items up on a jammed conveyor', () => {
    const w = mount(ConveyorBelt, { props: { running: true, speed: 1, jam: true, items: 3, labels: { jam: 'Stau' } } })
    expect(w.get('[data-testid="conveyor-state"]').text()).toBe('Stau')
    expect(w.findAll('.conveyor__item')).toHaveLength(3)
    expect(mount(ConveyorBelt, { props: { items: 20 } }).findAll('.conveyor__item')).toHaveLength(8)
  })

  it('shows tank level, volume and alarms', () => {
    const w = mount(MixerTank, { props: { level: 95, capacity: 1000, heating: true, agitatorRunning: true, locale: 'en' } })
    expect(w.get('[data-testid="mixer-level"]').text()).toBe('95 %')
    expect(w.text()).toContain('950 L')
    expect(w.classes()).toEqual(expect.arrayContaining(['mixer--high', 'mixer--heating', 'mixer--spin']))
  })

  it('maps the silo level and capacity', () => {
    const w = mount(SiloLevel, { props: { level: 10, capacity: 40, locale: 'en' } })
    expect(w.get('[data-testid="silo-level"]').text()).toBe('10 %')
    expect(w.text()).toContain('4.0 t')
    expect(w.classes()).toContain('silo--low')
  })

  it('applies the low-flow cut-off and the high alarm', () => {
    const w = mount(FlowMeter, { props: { value: 0.2, lowCut: 0.5, total: 1234.6, locale: 'en', tag: 'FIT-101' } })
    expect(w.get('[data-testid="flow-value"]').text()).toBe('0.0')
    expect(w.get('[data-testid="flow-total"]').text()).toBe('1,235')
    expect(w.text()).toContain('FIT')
    const high = mount(FlowMeter, { props: { value: 90, alarmHigh: 80 } })
    expect(high.classes()).toContain('flowmeter--high')
  })
})

describe('PidFaceplate', () => {
  const base = { pv: 60, sp: 65, out: 40, min: 0, max: 100, step: 0.5, editable: true }

  it('changes the setpoint in auto and the output in manual', async () => {
    const w = mount(PidFaceplate, { props: { ...base, mode: 'auto' as const } })
    await w.get('[data-testid="pid-up"]').trigger('click')
    expect(w.emitted('update:sp')).toEqual([[65.5]])
    await w.setProps({ mode: 'manual' })
    await w.get('[data-testid="pid-down"]').trigger('click')
    expect(w.emitted('update:out')).toEqual([[39]])
  })

  it('switches modes and offers cascade only when allowed', async () => {
    const w = mount(PidFaceplate, { props: base })
    expect(w.find('[data-testid="pid-mode-cascade"]').exists()).toBe(false)
    await w.get('[data-testid="pid-mode-manual"]').trigger('click')
    expect(w.emitted('update:mode')).toEqual([['manual']])
    await w.setProps({ allowCascade: true, mode: 'cascade' })
    expect(w.get('[data-testid="pid-up"]').attributes('disabled')).toBeDefined()
  })

  it('clamps the setpoint and hides controls when read-only', async () => {
    const w = mount(PidFaceplate, { props: { ...base, sp: 100 } })
    await w.get('[data-testid="pid-up"]').trigger('click')
    expect(w.emitted('update:sp')).toEqual([[100]])
    expect(mount(PidFaceplate, { props: { ...base, editable: false } }).find('.pid__controls').exists()).toBe(false)
  })

  it('raises the alarm state', () => {
    const w = mount(PidFaceplate, { props: { ...base, pv: 95, alarmHigh: 90 } })
    expect(w.classes()).toContain('pid--alarm')
  })
})

describe('sequence, interlocks and batch', () => {
  it('renders steps with transitions and progress', () => {
    const steps = [
      { id: 'a', name: 'Fill', state: 'done' as const, transition: 'LS-101 high' },
      { id: 'b', name: 'Heat', state: 'active' as const, elapsedS: 30, durationS: 120, transition: 'TT-101 >= SP' },
      { id: 'c', name: 'Drain', state: 'pending' as const },
    ]
    const w = mount(SequenceSteps, { props: { steps } })
    expect(w.findAll('.seq__transition')).toHaveLength(2)
    expect(w.find('.seq__transition--passed').text()).toContain('LS-101 high')
    expect(w.get('[data-testid="step-b"]').text()).toContain('30s / 2m 0s')
    expect(w.get('[data-testid="step-b"] .seq__progress span').attributes('style')).toContain('width: 25%')
    expect(mount(SequenceSteps, { props: { steps: [] } }).text()).toContain('No steps')
  })

  it('releases only when all conditions are met or bypassed', async () => {
    const items = [
      { id: 'door', name: 'Door closed', ok: true },
      { id: 'estop', name: 'E-stop released', ok: false },
    ]
    const w = mount(InterlockList, { props: { items, canBypass: true } })
    expect(w.get('[data-testid="interlock-summary"]').text()).toBe('Blocked')
    await w.get('[data-testid="bypass-estop"]').setValue(true)
    expect(w.emitted('bypass')).toEqual([['estop', true]])
    await w.setProps({ items: [items[0]!, { ...items[1]!, bypassed: true }] })
    expect(w.get('[data-testid="interlock-summary"]').text()).toBe('Released')
    expect(mount(InterlockList, { props: { items } }).find('input').exists()).toBe(false)
  })

  it('weights the batch phases equally', () => {
    const phases = [
      { id: 'p1', name: 'Charge', state: 'done' as const, progress: 0.2 },
      { id: 'p2', name: 'React', state: 'active' as const, progress: 0.5 },
      { id: 'p3', name: 'Cool', state: 'pending' as const, progress: 0 },
      { id: 'p4', name: 'Discharge', state: 'pending' as const, progress: 0 },
    ]
    const w = mount(BatchProgress, { props: { phases, state: 'running', batchId: 'B-1', locale: 'en' } })
    expect(w.get('[data-testid="batch-progress"]').text()).toBe('38 %')
    expect(w.get('[data-testid="batch-state"]').text()).toBe('Running')
    expect(mount(BatchProgress, { props: { phases: [] } }).get('[data-testid="batch-progress"]').text()).toBe('0 %')
  })
})
