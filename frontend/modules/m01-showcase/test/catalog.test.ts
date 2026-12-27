import { describe, expect, it } from 'vitest'
import { catalog, CATEGORY_ORDER, findEntry } from '../src/catalog'
import { toKebab } from '../src/catalog/types'
import messages from '../src/locales'
import { buildSnippet } from '../src/utils/snippet'

describe('catalog', () => {
  it('contains 119 custom components with descriptions in all languages', () => {
    const custom = catalog.filter((e) => e.source === 'custom')
    expect(custom).toHaveLength(119)
    for (const e of custom) {
      expect(messages.de.descriptions).toHaveProperty(e.name)
      expect(messages.en.descriptions).toHaveProperty(e.name)
    }
  })

  it('only uses known categories with translations', () => {
    for (const e of catalog) {
      expect(CATEGORY_ORDER).toContain(e.category)
      expect(messages.de.categories).toHaveProperty(e.category)
    }
  })

  it('has unique entries', () => {
    const keys = catalog.map((e) => `${e.source}/${e.name}`)
    expect(new Set(keys).size).toBe(keys.length)
  })

  it('defines controls only for props with defaults', () => {
    for (const e of catalog.filter((x) => x.custom)) {
      for (const c of e.custom!.controls) expect(e.custom!.defaults, `${e.name}.${c.key}`).toHaveProperty(c.key)
    }
  })

  it('finds entries by source and name', () => {
    expect(findEntry('vuetify', 'VBtn')?.category).toBe('buttons')
    expect(findEntry('vuetify', 'Nope')).toBeUndefined()
  })
})

describe('helpers', () => {
  it('converts names to kebab case', () => {
    expect(toKebab('VBtnToggle')).toBe('v-btn-toggle')
    expect(toKebab('VOtpInput')).toBe('v-otp-input')
  })

  it('builds snippets', () => {
    const code = buildSnippet('RadialGauge', { value: 42, unit: 'kW', showTicks: true, label: '' }, ['zones'], false)
    expect(code).toContain("import { RadialGauge } from '@app/components'")
    expect(code).toContain(':value="42"')
    expect(code).toContain('unit="kW"')
    expect(code).toContain('show-ticks')
    expect(code).toContain(':zones="zones"')
    expect(code).not.toContain('label=')
  })
})
