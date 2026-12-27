import { describe, expect, it } from 'vitest'
import mod from '../src'

describe('smarthome module', () => {
  it('exposes a valid module definition', () => {
    expect(mod.id).toBe('smarthome')
    expect(mod.routes.length).toBeGreaterThan(0)
    expect(mod.messages?.de).toHaveProperty('title')
  })
})
