import { describe, expect, it } from 'vitest'
import mod from '../src'

describe('automation module', () => {
  it('exposes a valid module definition', () => {
    expect(mod.id).toBe('automation')
    expect(mod.routes.length).toBeGreaterThan(0)
    expect(mod.messages?.de).toHaveProperty('title')
  })
})
