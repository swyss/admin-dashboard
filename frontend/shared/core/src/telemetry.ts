import { API_PREFIX, isTelemetry, TELEMETRY_EVENT, type Telemetry } from '@app/api'
import { onBeforeUnmount, readonly, ref, shallowRef, type Ref } from 'vue'

export type StreamStatus = 'connecting' | 'open' | 'error' | 'closed'

export interface TelemetryStream {
  data: Readonly<Ref<Telemetry | null>>
  status: Readonly<Ref<StreamStatus>>
  close: () => void
}

/**
 * Subscribes to the telemetry SSE stream. EventSource reconnects on its own
 * (server sends retry: 3000). Payloads are validated before use.
 */
export function useTelemetryStream(onData?: (t: Telemetry) => void): TelemetryStream {
  const data = shallowRef<Telemetry | null>(null)
  const status = ref<StreamStatus>('connecting')
  let source: EventSource | null = null

  if (typeof EventSource !== 'undefined') {
    source = new EventSource(`${API_PREFIX}/telemetry/stream`, { withCredentials: true })
    source.onopen = () => (status.value = 'open')
    source.onerror = () => {
      status.value = source?.readyState === EventSource.CLOSED ? 'closed' : 'error'
    }
    source.addEventListener(TELEMETRY_EVENT, (event) => {
      let payload: unknown
      try {
        payload = JSON.parse((event as MessageEvent<string>).data)
      } catch {
        return
      }
      if (!isTelemetry(payload)) return
      data.value = payload
      onData?.(payload)
    })
  } else {
    status.value = 'closed'
  }

  const close = () => {
    source?.close()
    status.value = 'closed'
  }
  onBeforeUnmount(close)

  return { data: readonly(data) as Readonly<Ref<Telemetry | null>>, status: readonly(status), close }
}
