import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, ApiRequestError, errorMessage, setUnauthorizedHandler } from '../src/api'
import { defineAppModule, validateModules } from '../src/module'

const route = { path: '', component: { render: () => null } }

describe('module contract', () => {
  it('rejects invalid ids', () => {
    expect(() => defineAppModule({ id: 'Bad Id', order: 0, titleKey: 'x', icon: 'mdi-x', routes: [route] })).toThrow()
  })

  it('sorts modules and rejects duplicates', () => {
    const a = defineAppModule({ id: 'aa', order: 2, titleKey: 'a', icon: 'mdi-a', routes: [route] })
    const b = defineAppModule({ id: 'bb', order: 1, titleKey: 'b', icon: 'mdi-b', routes: [route] })
    expect(validateModules([a, b]).map((m) => m.id)).toEqual(['bb', 'aa'])
    expect(() => validateModules([a, a])).toThrow(/Duplicate/)
  })
})

describe('api client', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    setUnauthorizedHandler(null)
  })

  it('sends CSRF header and JSON body', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }))
    vi.stubGlobal('fetch', fetchMock)
    await expect(api('/x', { method: 'POST', body: { a: 1 } })).resolves.toEqual({ ok: true })
    const [url, init] = fetchMock.mock.calls[0]!
    expect(url).toBe('/api/v1/x')
    expect(init.headers['X-Requested-With']).toBe('XMLHttpRequest')
    expect(init.body).toBe('{"a":1}')
  })

  it('maps API errors and triggers the unauthorized handler', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ error: { code: 'UNAUTHORIZED', message: 'nope' } }), { status: 401 }),
      ),
    )
    const err = await api('/devices').catch((e: unknown) => e)
    expect(err).toBeInstanceOf(ApiRequestError)
    expect((err as ApiRequestError).code).toBe('UNAUTHORIZED')
    expect(handler).toHaveBeenCalledOnce()
  })

  it('maps network failures', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    await expect(api('/x')).rejects.toMatchObject({ code: 'NETWORK_ERROR' })
  })

  /** Never answers; rejects with the abort reason like the real fetch. */
  const hangingFetch = () =>
    vi.fn(
      (_url: string, init: RequestInit) =>
        new Promise<Response>((_resolve, reject) => {
          const signal = init.signal!
          if (signal.aborted) reject(signal.reason)
          else signal.addEventListener('abort', () => reject(signal.reason))
        }),
    )

  it('reports timeouts', async () => {
    vi.stubGlobal('fetch', hangingFetch())
    await expect(api('/x', { timeoutMs: 5 })).rejects.toMatchObject({ code: 'TIMEOUT' })
  })

  it('reports a deliberate abort as ABORTED, whatever the reason', async () => {
    vi.stubGlobal('fetch', hangingFetch())
    for (const reason of [undefined, 'superseded']) {
      const controller = new AbortController()
      const request = api('/x', { signal: controller.signal })
      controller.abort(reason)
      await expect(request).rejects.toMatchObject({ code: 'ABORTED' })
    }
  })

  it('does not send a request for an already aborted signal', async () => {
    const fetchMock = hangingFetch()
    vi.stubGlobal('fetch', fetchMock)
    await expect(api('/x', { signal: AbortSignal.abort(), timeoutMs: 50 })).rejects.toMatchObject({ code: 'ABORTED' })
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('does not resolve when aborted while the body is being read', async () => {
    const controller = new AbortController()
    const res = new Response('{}', { status: 200 })
    vi.spyOn(res, 'json').mockImplementation(() => {
      controller.abort()
      return Promise.reject(new DOMException('Aborted', 'AbortError'))
    })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(res))
    await expect(api('/x', { signal: controller.signal })).rejects.toMatchObject({ code: 'ABORTED' })
  })

  it('removes its abort listener after the request', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 204 })))
    const { signal } = new AbortController()
    const add = vi.spyOn(signal, 'addEventListener')
    const remove = vi.spyOn(signal, 'removeEventListener')
    await api('/x', { signal })
    expect(add).toHaveBeenCalledOnce()
    expect(remove).toHaveBeenCalledWith('abort', add.mock.calls[0]![1])
  })
})

describe('errorMessage', () => {
  it('returns the message of errors and stringifies anything else', () => {
    expect(errorMessage(new ApiRequestError(500, 'X', 'boom'))).toBe('boom')
    expect(errorMessage('plain')).toBe('plain')
    expect(errorMessage(42)).toBe('42')
  })
})
