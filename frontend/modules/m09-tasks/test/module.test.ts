import { describe, expect, it } from 'vitest'
import mod from '../src'

describe('tasks module', () => {
  it('exposes a valid module definition', () => {
    expect(mod.id).toBe('tasks')
    expect(mod.routes.length).toBeGreaterThan(0)
    expect(mod.messages?.de).toHaveProperty('title')
  })
})
