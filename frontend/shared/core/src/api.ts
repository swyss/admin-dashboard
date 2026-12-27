import { API_PREFIX, isApiError } from '@app/api'

export class ApiRequestError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
  ) {
    super(message)
    this.name = 'ApiRequestError'
  }
}

/** Readable message of a caught value (anything can be thrown). */
export function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err)
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  timeoutMs?: number
  signal?: AbortSignal
}

type UnauthorizedHandler = () => void
let onUnauthorized: UnauthorizedHandler | null = null

/** Registers a global handler for 401 responses (e.g. redirect to login). */
export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  onUnauthorized = handler
}

/**
 * Minimal JSON client: same-origin cookies, CSRF header, timeout, typed errors.
 * Paths are relative to the API prefix, e.g. api('/devices').
 * Aborting via `signal` fails with code 'ABORTED', running out of time with 'TIMEOUT'.
 */
export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { signal } = options
  const aborted = () => new ApiRequestError(0, 'ABORTED', 'Request was aborted')
  if (signal?.aborted) throw aborted()

  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(new DOMException('Request timed out', 'TimeoutError')), options.timeoutMs ?? 10_000)
  const abort = () => controller.abort(signal?.reason)
  signal?.addEventListener('abort', abort, { once: true })

  try {
    const res = await fetch(`${API_PREFIX}${path}`, {
      method: options.method ?? 'GET',
      credentials: 'same-origin',
      headers: {
        Accept: 'application/json',
        'X-Requested-With': 'XMLHttpRequest',
        ...(options.body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      },
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    })

    if (res.status === 204) return undefined as T
    const payload: unknown = await res.json().catch((err: unknown) => {
      if (controller.signal.aborted) throw err
      return null
    })

    if (!res.ok) {
      const code = isApiError(payload) ? payload.error.code : 'HTTP_ERROR'
      const message = isApiError(payload) ? payload.error.message : `HTTP ${res.status}`
      if (res.status === 401 && !path.startsWith('/auth/')) onUnauthorized?.()
      throw new ApiRequestError(res.status, code, message)
    }
    return payload as T
  } catch (err) {
    if (err instanceof ApiRequestError) throw err
    if (signal?.aborted) throw aborted()
    if (controller.signal.aborted) throw new ApiRequestError(0, 'TIMEOUT', 'Request timed out')
    throw new ApiRequestError(0, 'NETWORK_ERROR', 'Network error')
  } finally {
    clearTimeout(timeout)
    signal?.removeEventListener('abort', abort)
  }
}
