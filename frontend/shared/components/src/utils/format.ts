// -----------------------------------------------------------------------------
// Display formatting shared by the monitoring and weather components
// -----------------------------------------------------------------------------
import type { TimeFormat } from '../types'
import { formatNumber } from './math'

const BYTE_UNITS = ['B', 'KB', 'MB', 'GB', 'TB', 'PB']

/** 1536 -> "1.5 KB" (binary steps, SI-style labels as shown by most tools). */
export function formatBytes(bytes: number | null | undefined, locale?: string, decimals = 1): string {
  if (bytes === null || bytes === undefined || !Number.isFinite(bytes)) return '–'
  let value = Math.abs(bytes)
  let unit = 0
  while (value >= 1024 && unit < BYTE_UNITS.length - 1) {
    value /= 1024
    unit++
  }
  return `${bytes < 0 ? '-' : ''}${formatNumber(value, unit === 0 ? 0 : decimals, locale)} ${BYTE_UNITS[unit]}`
}

/** Bytes per second as bit rate: 125000 -> "1.0 Mbit/s". */
export function formatBitRate(bytesPerSecond: number | null | undefined, locale?: string): string {
  if (bytesPerSecond === null || bytesPerSecond === undefined || !Number.isFinite(bytesPerSecond)) return '–'
  const units = ['bit/s', 'kbit/s', 'Mbit/s', 'Gbit/s']
  let value = bytesPerSecond * 8
  let unit = 0
  while (value >= 1000 && unit < units.length - 1) {
    value /= 1000
    unit++
  }
  return `${formatNumber(value, unit === 0 ? 0 : 1, locale)} ${units[unit]}`
}

/** Seconds -> "3d 4h", "2h 15m", "45s". */
export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds) || seconds < 0) return '–'
  const s = Math.floor(seconds)
  const d = Math.floor(s / 86_400)
  const h = Math.floor((s % 86_400) / 3600)
  const m = Math.floor((s % 3600) / 60)
  if (d > 0) return `${d}d ${h}h`
  if (h > 0) return `${h}h ${m}m`
  if (m > 0) return `${m}m ${s % 60}s`
  return `${s}s`
}

export function toDate(value: string | number | Date): Date {
  return value instanceof Date ? value : new Date(value)
}

/** Parses "YYYY-MM-DD" as a local calendar date (not UTC midnight). */
export function parseDay(value: string): Date {
  const [y, m, d] = value.slice(0, 10).split('-').map(Number)
  return new Date(y ?? 1970, (m ?? 1) - 1, d ?? 1)
}

export function formatTime(value: string | number | Date, mode: TimeFormat, locale?: string, timeZone?: string): string {
  const date = typeof value === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(value) ? parseDay(value) : toDate(value)
  if (Number.isNaN(date.getTime())) return '–'
  const options: Intl.DateTimeFormatOptions =
    mode === 'hour'
      ? { hour: '2-digit' }
      : mode === 'time'
        ? { hour: '2-digit', minute: '2-digit' }
        : mode === 'day'
          ? { weekday: 'short', day: 'numeric', month: 'numeric' }
          : mode === 'month'
            ? { month: 'short' }
            : { day: 'numeric', month: 'numeric', hour: '2-digit', minute: '2-digit' }
  return new Intl.DateTimeFormat(locale, { ...options, timeZone }).format(date)
}

export function formatWeekday(day: string, locale?: string): string {
  return new Intl.DateTimeFormat(locale, { weekday: 'short' }).format(parseDay(day))
}
