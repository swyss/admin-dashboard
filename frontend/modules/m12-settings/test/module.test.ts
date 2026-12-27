import { describe, expect, it } from 'vitest'
import mod from '../src'
import messages from '../src/locales'

describe('settings module', () => {
  it('is restricted to administrators', () => {
    expect(mod.id).toBe('settings')
    expect(mod.roles).toEqual(['admin'])
  })

  it('has the same message keys in both languages', () => {
    const keys = (o: object, prefix = ''): string[] =>
      Object.entries(o).flatMap(([k, v]) => (v && typeof v === 'object' ? keys(v, `${prefix}${k}.`) : [`${prefix}${k}`]))
    expect(keys(messages.en).sort()).toEqual(keys(messages.de).sort())
  })
})
