// -----------------------------------------------------------------------------
// Numeric and geometric helpers shared by the SVG components
// -----------------------------------------------------------------------------

export function clamp(value: number, min: number, max: number): number {
  if (Number.isNaN(value)) return min
  return Math.min(max, Math.max(min, value))
}

/** Maps value from [min, max] to [0, 1] (clamped). Returns 0 for an empty range. */
export function toFraction(value: number, min: number, max: number): number {
  if (max <= min) return 0
  return clamp((value - min) / (max - min), 0, 1)
}

/** Rounds value to the nearest step relative to min, then clamps. */
export function snapToStep(value: number, min: number, max: number, step: number): number {
  if (step <= 0) return clamp(value, min, max)
  const snapped = Math.round((value - min) / step) * step + min
  // Avoid floating point artifacts such as 0.30000000000000004
  const decimals = (String(step).split('.')[1] ?? '').length
  return clamp(Number(snapped.toFixed(decimals)), min, max)
}

export interface Point {
  x: number
  y: number
}

/** Angle in degrees, 0 = 12 o'clock, clockwise positive. */
export function polarToCartesian(cx: number, cy: number, radius: number, angleDeg: number): Point {
  const rad = ((angleDeg - 90) * Math.PI) / 180
  return { x: cx + radius * Math.cos(rad), y: cy + radius * Math.sin(rad) }
}

/** SVG path for an arc between two angles (degrees, clockwise). */
export function describeArc(cx: number, cy: number, radius: number, startDeg: number, endDeg: number): string {
  const sweep = endDeg - startDeg
  if (Math.abs(sweep) < 0.001) return ''
  // A full circle cannot be drawn with a single arc command.
  if (Math.abs(sweep) >= 360) {
    return `${describeArc(cx, cy, radius, startDeg, startDeg + 180)} ${describeArc(cx, cy, radius, startDeg + 180, startDeg + 359.999)}`
  }
  const start = polarToCartesian(cx, cy, radius, startDeg)
  const end = polarToCartesian(cx, cy, radius, endDeg)
  const largeArc = Math.abs(sweep) > 180 ? 1 : 0
  const sweepFlag = sweep > 0 ? 1 : 0
  return `M ${fmt(start.x)} ${fmt(start.y)} A ${radius} ${radius} 0 ${largeArc} ${sweepFlag} ${fmt(end.x)} ${fmt(end.y)}`
}

/** Pointer angle relative to a centre, 0 = 12 o'clock, range [0, 360). */
export function angleFromPoint(cx: number, cy: number, x: number, y: number): number {
  const deg = (Math.atan2(y - cy, x - cx) * 180) / Math.PI + 90
  return (deg + 360) % 360
}

export function linearTicks(min: number, max: number, count: number): number[] {
  if (count < 2 || max <= min) return [min, max]
  const step = (max - min) / (count - 1)
  return Array.from({ length: count }, (_, i) => Number((min + i * step).toFixed(6)))
}

/** "Nice" axis bounds and ticks (1, 2, 2.5, 5 x 10^n steps) covering [min, max]. */
export function niceScale(min: number, max: number, maxTicks = 5): { min: number; max: number; ticks: number[] } {
  if (!(max > min)) return { min, max: min + 1, ticks: [min, min + 1] }
  const rough = (max - min) / Math.max(1, maxTicks - 1)
  const mag = 10 ** Math.floor(Math.log10(rough))
  const step = ([1, 2, 2.5, 5, 10].find((m) => m * mag >= rough) ?? 10) * mag
  const lo = Math.floor(min / step) * step
  const hi = Math.ceil(max / step) * step
  const ticks: number[] = []
  for (let v = lo; v <= hi + step / 2; v += step) ticks.push(Number(v.toPrecision(12)))
  return { min: lo, max: hi, ticks }
}

export function formatNumber(value: number, decimals = 1, locale?: string): string {
  if (!Number.isFinite(value)) return '–'
  return new Intl.NumberFormat(locale, { minimumFractionDigits: decimals, maximumFractionDigits: decimals }).format(value)
}

function fmt(n: number): string {
  return n.toFixed(3)
}
