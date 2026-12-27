import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import ConnectionStateBar from '../src/components/ConnectionStateBar.vue'
import CoreLoadGrid from '../src/components/CoreLoadGrid.vue'
import DatastoreStatus from '../src/components/DatastoreStatus.vue'
import DiskUsageList from '../src/components/DiskUsageList.vue'
import InterfaceList from '../src/components/InterfaceList.vue'
import MemoryBar from '../src/components/MemoryBar.vue'
import PortTable from '../src/components/PortTable.vue'
import ProbeList from '../src/components/ProbeList.vue'
import ProcessTable from '../src/components/ProcessTable.vue'
import ThroughputChart from '../src/components/ThroughputChart.vue'
import { formatBitRate, formatBytes, formatDuration } from '../src/utils/format'

describe('format helpers', () => {
  it('formats bytes, rates and durations', () => {
    expect(formatBytes(1536, 'en')).toBe('1.5 KB')
    expect(formatBytes(512, 'en')).toBe('512 B')
    expect(formatBitRate(125_000, 'en')).toBe('1.0 Mbit/s')
    expect(formatDuration(93_784)).toBe('1d 2h')
    expect(formatDuration(59)).toBe('59s')
    expect(formatDuration(null)).toBe('–')
  })
})

describe('network components', () => {
  const iface = { name: 'eth0', isUp: true, speedMbps: 1000, addresses: [{ family: 'ipv4', address: '10.0.0.2' }], rxRate: 125_000, txRate: 0, rxBytes: 2048, txBytes: 0, errorsIn: 2 }

  it('lists interfaces with rates and errors', () => {
    const w = mount(InterfaceList, { props: { interfaces: [iface, { ...iface, name: 'lo', isUp: true, rxBytes: 0 }], compact: true, locale: 'en' } })
    expect(w.findAll('.ifaces__row')).toHaveLength(1)
    expect(w.text()).toContain('↓ 1.0 Mbit/s')
    expect(w.text()).toContain('Errors 2')
  })

  it('picks a bit-rate unit for the chart', () => {
    const w = mount(ThroughputChart, { props: { points: [{ time: '2026-12-20T10:00:00Z', rxRate: 2_000_000, txRate: 10_000 }, { time: '2026-12-20T10:00:05Z', rxRate: 1_000_000, txRate: 0 }] } })
    expect(w.attributes('aria-label')).toContain('Download 8.0 to 16.0')
  })

  it('shows probe states', () => {
    const probes = [
      { name: 'dns', host: '1.1.1.1', port: 53, ok: true, latencyMs: 12.3, availability: 1, history: [] },
      { name: 'slow', host: 'x', port: 443, ok: true, latencyMs: 400, availability: 0.5, history: [] },
      { name: 'down', host: 'y', port: 80, ok: false, latencyMs: null, error: 'timeout', history: [] },
    ]
    const w = mount(ProbeList, { props: { probes, locale: 'en' } })
    expect(w.find('[data-testid="probe-dns"] .probes__led--ok').exists()).toBe(true)
    expect(w.find('[data-testid="probe-slow"] .probes__led--warning').exists()).toBe(true)
    expect(w.get('[data-testid="probe-down"]').text()).toContain('Unreachable (timeout)')
  })

  it('stacks connection states', () => {
    const w = mount(ConnectionStateBar, { props: { states: [{ state: 'ESTABLISHED', count: 3 }, { state: 'LISTEN', count: 1 }] } })
    expect(w.get('.cstate__bar span').attributes('style')).toContain('width: 75%')
    expect(w.text()).toContain('Total 4')
  })

  it('flags ports bound to all interfaces', () => {
    const w = mount(PortTable, { props: { ports: [{ port: 5432, protocol: 'tcp', address: '0.0.0.0' }, { port: 8000, protocol: 'tcp', address: '127.0.0.1' }] } })
    expect(w.findAll('.ports__exposed')).toHaveLength(1)
    expect(w.text()).toContain('PostgreSQL')
  })
})

describe('system components', () => {
  it('colours cores by load', () => {
    const w = mount(CoreLoadGrid, { props: { cores: [10, 75, 95] } })
    expect(w.findAll('.cores__fill--ok')).toHaveLength(1)
    expect(w.findAll('.cores__fill--warning')).toHaveLength(1)
    expect(w.findAll('.cores__fill--error')).toHaveLength(1)
  })

  it('shows memory and swap', () => {
    const w = mount(MemoryBar, { props: { total: 8 * 1024 ** 3, used: 7.5 * 1024 ** 3, swapTotal: 1024 ** 3, swapUsed: 0, locale: 'en' } })
    expect(w.find('[data-testid="mem-memory"] .mem__fill--error').exists()).toBe(true)
    expect(w.find('[data-testid="mem-swap"]').exists()).toBe(true)
  })

  it('lists disks and sorts processes', async () => {
    const disks = mount(DiskUsageList, { props: { disks: [{ mountpoint: '/', total: 100, used: 85, percent: 85 }] } })
    expect(disks.find('.disks__fill--warning').exists()).toBe(true)
    const w = mount(ProcessTable, {
      props: { processes: [{ pid: 2, name: 'b', cpuPercent: 1, memoryPercent: 9 }, { pid: 1, name: 'a', cpuPercent: 5, memoryPercent: 1 }] },
    })
    expect(w.findAll('tbody tr')[0]!.text()).toContain('a')
    await w.get('[data-testid="sort-memoryPercent"]').trigger('click')
    expect(w.findAll('tbody tr')[0]!.text()).toContain('b')
  })

  it('formats data store details', () => {
    const w = mount(DatastoreStatus, {
      props: { stores: [{ key: 'redis', name: 'Redis', ok: true, version: '8.2', latencyMs: 0.4, uptimeSeconds: 7200, details: { memory: '1048576', hitRate: '0.95' } }], locale: 'en' },
    })
    expect(w.text()).toContain('1.0 MB')
    expect(w.text()).toContain('95.0 %')
    expect(w.text()).toContain('2h 0m')
  })
})
