import { flushPromises, mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import BarcodeView from '../src/components/BarcodeView.vue'
import NetworkGraph from '../src/components/NetworkGraph.vue'
import SankeyDiagram from '../src/components/SankeyDiagram.vue'
import { useRollingBuffer } from '../src/composables/useRollingBuffer'

describe('SankeyDiagram', () => {
  it('lays out nodes and drops invalid links', () => {
    const w = mount(SankeyDiagram, {
      props: {
        nodes: [
          { id: 'a', name: 'A' },
          { id: 'b', name: 'B' },
        ],
        links: [
          { source: 'a', target: 'b', value: 5 },
          { source: 'a', target: 'missing', value: 3 },
          { source: 'b', target: 'a', value: 0 },
        ],
      },
    })
    expect(w.findAll('.sankey__link')).toHaveLength(1)
    expect(w.findAll('.sankey__node')).toHaveLength(2)
  })
})

describe('NetworkGraph', () => {
  it('renders nodes, links and legend groups', () => {
    const w = mount(NetworkGraph, {
      props: {
        nodes: [
          { id: '1', label: 'Gateway', group: 'core' },
          { id: '2', label: 'Sensor', group: 'edge' },
        ],
        links: [{ source: '1', target: '2' }],
      },
    })
    expect(w.findAll('.network__node')).toHaveLength(2)
    expect(w.findAll('.network__link')).toHaveLength(1)
    expect(w.findAll('.network__legend-item')).toHaveLength(2)
    w.unmount()
  })
})

describe('BarcodeView', () => {
  it('renders a QR code as image data URL', async () => {
    const w = mount(BarcodeView, { props: { type: 'qrcode', text: 'hello' } })
    await flushPromises()
    await new Promise((r) => setTimeout(r, 50))
    await flushPromises()
    const img = w.get('img')
    expect(img.attributes('src')).toMatch(/^data:image\/svg\+xml/)
    expect(w.emitted('rendered')).toBeTruthy()
  })

  it('reports invalid EAN input', async () => {
    const w = mount(BarcodeView, { props: { type: 'ean13', text: 'abc' } })
    await flushPromises()
    expect(w.get('[role="alert"]').text()).toContain('Invalid input')
  })
})

describe('useRollingBuffer', () => {
  it('keeps the newest values', () => {
    const buf = useRollingBuffer(3)
    for (const v of [1, 2, 3, 4]) buf.push(v)
    expect(buf.values.value).toEqual([2, 3, 4])
    expect(() => useRollingBuffer(0)).toThrow(RangeError)
  })
})
