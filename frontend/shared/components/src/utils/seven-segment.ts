// -----------------------------------------------------------------------------
// Seven-segment encoding
//
//    aaa
//   f   b
//    ggg
//   e   c
//    ddd   (dp)
// -----------------------------------------------------------------------------

export type Segment = 'a' | 'b' | 'c' | 'd' | 'e' | 'f' | 'g'

export const SEGMENT_MAP: Readonly<Record<string, string>> = {
  '0': 'abcdef',
  '1': 'bc',
  '2': 'abdeg',
  '3': 'abcdg',
  '4': 'bcfg',
  '5': 'acdfg',
  '6': 'acdefg',
  '7': 'abc',
  '8': 'abcdefg',
  '9': 'abcdfg',
  A: 'abcefg',
  B: 'cdefg',
  C: 'adef',
  D: 'bcdeg',
  E: 'adefg',
  F: 'aefg',
  G: 'acdef',
  H: 'bcefg',
  I: 'ef',
  J: 'bcde',
  L: 'def',
  N: 'ceg',
  O: 'cdeg',
  P: 'abefg',
  R: 'eg',
  S: 'acdfg',
  T: 'defg',
  U: 'bcdef',
  Y: 'bcdfg',
  '-': 'g',
  _: 'd',
  '°': 'abfg',
  ' ': '',
}

export interface DigitCell {
  char: string
  segments: ReadonlySet<Segment>
  dot: boolean
}

/**
 * Splits a display string into cells. A '.' or ',' attaches to the previous
 * cell as decimal point. Unknown characters render blank.
 */
export function encodeDisplay(text: string): DigitCell[] {
  const cells: DigitCell[] = []
  for (const raw of text) {
    if ((raw === '.' || raw === ',') && cells.length > 0 && !cells[cells.length - 1]!.dot) {
      cells[cells.length - 1]!.dot = true
      continue
    }
    const char = raw.toUpperCase()
    const pattern = raw === '.' || raw === ',' ? '' : (SEGMENT_MAP[char] ?? '')
    cells.push({ char, segments: new Set(pattern.split('') as Segment[]), dot: raw === '.' || raw === ',' })
  }
  return cells
}

/** Formats a value for a fixed number of digit cells (dots do not count). */
export function formatForDisplay(value: number | string, digits: number, decimals: number): string {
  let text: string
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) return '-'.repeat(digits)
    text = value.toFixed(decimals)
  } else {
    text = value
  }
  const cellCount = text.replace(/[.,]/g, '').length
  if (cellCount > digits) {
    // Overflow indicator instead of silently truncating significant digits
    return typeof value === 'number' ? 'E'.padStart(digits, ' ') : text.slice(0, digits)
  }
  return ' '.repeat(digits - cellCount) + text
}
