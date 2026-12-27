// -----------------------------------------------------------------------------
// Text helpers: line diff, inline task syntax
// -----------------------------------------------------------------------------
import type { DiffLine, TaskDraft, TaskPriority } from '../types'

/** Line-based diff (LCS). Inputs above `maxLines` fall back to a full replace. */
export function diffLines(before: string, after: string, maxLines = 2000): DiffLine[] {
  const a = before.split('\n')
  const b = after.split('\n')
  if (a.length > maxLines || b.length > maxLines) {
    return [
      ...a.map((text, i) => ({ type: 'removed' as const, text, oldNumber: i + 1, newNumber: null })),
      ...b.map((text, i) => ({ type: 'added' as const, text, oldNumber: null, newNumber: i + 1 })),
    ]
  }
  const n = a.length
  const m = b.length
  // lcs[i][j]: common subsequence length of a[i..] and b[j..]
  const lcs: Uint32Array[] = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1))
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      lcs[i]![j] = a[i] === b[j] ? lcs[i + 1]![j + 1]! + 1 : Math.max(lcs[i + 1]![j]!, lcs[i]![j + 1]!)
    }
  }
  const out: DiffLine[] = []
  let i = 0
  let j = 0
  while (i < n && j < m) {
    if (a[i] === b[j]) {
      out.push({ type: 'same', text: a[i]!, oldNumber: i + 1, newNumber: j + 1 })
      i++
      j++
    } else if (lcs[i + 1]![j]! >= lcs[i]![j + 1]!) {
      out.push({ type: 'removed', text: a[i]!, oldNumber: i + 1, newNumber: null })
      i++
    } else {
      out.push({ type: 'added', text: b[j]!, oldNumber: null, newNumber: j + 1 })
      j++
    }
  }
  while (i < n) out.push({ type: 'removed', text: a[i]!, oldNumber: ++i, newNumber: null })
  while (j < m) out.push({ type: 'added', text: b[j]!, oldNumber: null, newNumber: ++j })
  return out
}

const PRIORITY = /(?:^|\s)!(high|medium|low|hoch|mittel|tief)\b/i
const DUE = /(?:^|\s)@(\d{4}-\d{2}-\d{2})\b/
const TAG = /(?:^|\s)#([\p{L}\p{N}_-]{1,40})/gu
const PRIORITY_ALIASES: Record<string, TaskPriority> = { hoch: 'high', mittel: 'medium', tief: 'low' }

/** "Milch kaufen !high @2026-12-24 #einkauf" -> text, priority, due, tags. */
export function parseTaskInput(input: string): TaskDraft {
  const priorityMatch = PRIORITY.exec(input)
  const dueMatch = DUE.exec(input)
  const tags = [...input.matchAll(TAG)].map((m) => m[1]!)
  const raw = priorityMatch?.[1]?.toLowerCase()
  const text = input.replace(PRIORITY, ' ').replace(DUE, ' ').replace(TAG, ' ').replace(/\s+/g, ' ').trim()
  const due = dueMatch && !Number.isNaN(Date.parse(dueMatch[1]!)) ? dueMatch[1]! : null
  return {
    text,
    priority: raw ? (PRIORITY_ALIASES[raw] ?? (raw as TaskPriority)) : null,
    due,
    tags: [...new Set(tags)],
  }
}

export function monthKey(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`
}

export function shiftMonth(month: string, delta: number): string {
  const [y, m] = month.split('-').map(Number)
  return monthKey(new Date(y!, m! - 1 + delta, 1))
}
