/* eslint-disable vue/one-component-per-file -- small inline test components */
import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import { defineComponent, h } from 'vue'
import TankLevel from '../src/components/TankLevel.vue'
import { applyComponentDefaults, builtInDefault, configurableProps } from '../src/utils/defaults'

describe('component defaults', () => {
  it('changes the default of optional scalar props only', () => {
    const Demo = defineComponent({
      props: {
        size: { type: Number, default: 10 },
        color: { type: [String, null], default: null },
        animated: { type: Boolean, default: true },
        value: { type: Number, required: true },
        items: { type: Array, default: () => [] },
      },
      setup: (p) => () => h('span', `${p.value}/${p.size}/${p.color}/${p.animated}`),
    })
    expect(configurableProps(Demo).sort()).toEqual(['animated', 'color', 'size'])
    const applied = applyComponentDefaults(
      { Demo },
      { Demo: { size: 42, color: 'success', animated: false, value: 1, items: 'x', unknown: 1 }, Missing: { a: 1 } },
    )
    expect(applied.sort()).toEqual(['Demo.animated', 'Demo.color', 'Demo.size'])
    expect(mount(Demo, { props: { value: 7 } }).text()).toBe('7/42/success/false')
    // Explicit props still win
    expect(mount(Demo, { props: { value: 7, size: 3 } }).text()).toBe('7/3/success/false')
    expect(builtInDefault(Demo, 'size')).toBe(10)
  })

  it('rejects values of the wrong type', () => {
    const Demo = defineComponent({ props: { size: { type: Number, default: 10 } }, setup: (p) => () => h('i', String(p.size)) })
    expect(applyComponentDefaults({ Demo }, { Demo: { size: '20' } })).toEqual([])
    expect(applyComponentDefaults({ Demo }, { Demo: { size: Number.NaN } })).toEqual([])
    expect(mount(Demo).text()).toBe('10')
  })

  it('works with compiled single file components', () => {
    expect(configurableProps(TankLevel)).toContain('unit')
    applyComponentDefaults({ TankLevel }, { TankLevel: { unit: 'm³', capacity: 1000 } })
    const w = mount(TankLevel, { props: { value: 50 } })
    expect(w.text()).toContain('m³')
    expect(builtInDefault(TankLevel, 'unit')).not.toBe('m³')
  })
})
