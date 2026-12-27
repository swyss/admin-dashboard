import { components } from '@app/components'
import { afterEach, describe, expect, it, vi } from 'vitest'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.resetModules()
})

describe('ensureComponentDefaults', () => {
  it('loads the defaults once and applies them to the components', async () => {
    const fetch = vi.fn(() => Promise.resolve(new Response(JSON.stringify({ TankLevel: { unit: 'hl' } }), { status: 200 })))
    vi.stubGlobal('fetch', fetch)
    const { ensureComponentDefaults } = await import('../src/componentDefaults')
    await ensureComponentDefaults()
    await ensureComponentDefaults()
    expect(fetch).toHaveBeenCalledTimes(1)
    const unit = (components.TankLevel as { props: Record<string, { default?: unknown }> }).props.unit
    expect(unit?.default).toBe('hl')
  })

  it('retries after a failed request', async () => {
    const fetch = vi.fn(() => Promise.reject(new TypeError('offline')))
    vi.stubGlobal('fetch', fetch)
    const { ensureComponentDefaults } = await import('../src/componentDefaults')
    await ensureComponentDefaults()
    await ensureComponentDefaults()
    expect(fetch).toHaveBeenCalledTimes(2)
  })
})
