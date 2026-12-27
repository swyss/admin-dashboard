<script setup lang="ts">
import { computed } from 'vue'
import { diffLines } from '../utils/text'

const props = withDefaults(
  defineProps<{
    before: string
    after: string
    /** Unchanged lines shown around a change */
    context?: number
    labels?: Partial<{ added: string; removed: string; identical: string; skipped: string }>
  }>(),
  { context: 3, labels: () => ({}) },
)

const t = computed(() => ({ added: 'added', removed: 'removed', identical: 'No differences', skipped: '{n} unchanged lines', ...props.labels }))
const lines = computed(() => diffLines(props.before, props.after))
const stats = computed(() => ({
  added: lines.value.filter((l) => l.type === 'added').length,
  removed: lines.value.filter((l) => l.type === 'removed').length,
}))
// Collapse long unchanged runs to the configured context
const visible = computed(() => {
  const keep = lines.value.map(() => false)
  lines.value.forEach((l, i) => {
    if (l.type === 'same') return
    for (let j = Math.max(0, i - props.context); j <= Math.min(lines.value.length - 1, i + props.context); j++) keep[j] = true
  })
  const out: ({ kind: 'line'; index: number } | { kind: 'gap'; count: number })[] = []
  let gap = 0
  keep.forEach((k, i) => {
    if (k) {
      if (gap) out.push({ kind: 'gap', count: gap })
      gap = 0
      out.push({ kind: 'line', index: i })
    } else gap++
  })
  if (gap && out.length) out.push({ kind: 'gap', count: gap })
  return out
})
</script>

<template>
  <div class="diff">
    <div class="diff__stats" data-testid="diff-stats">
      <span class="diff__plus">+{{ stats.added }} {{ t.added }}</span>
      <span class="diff__minus">−{{ stats.removed }} {{ t.removed }}</span>
    </div>
    <p v-if="!stats.added && !stats.removed" class="diff__same">{{ t.identical }}</p>
    <table v-else class="diff__table">
      <tbody>
        <template v-for="(v, i) in visible" :key="i">
          <tr v-if="v.kind === 'gap'" class="diff__gap">
            <td colspan="3">{{ t.skipped.replace('{n}', String(v.count)) }}</td>
          </tr>
          <tr v-else :class="`diff__line--${lines[v.index]!.type}`">
            <td class="diff__num">{{ lines[v.index]!.oldNumber ?? '' }}</td>
            <td class="diff__num">{{ lines[v.index]!.newNumber ?? '' }}</td>
            <td class="diff__text">
              <span class="diff__sign" aria-hidden="true">{{ lines[v.index]!.type === 'added' ? '+' : lines[v.index]!.type === 'removed' ? '−' : ' ' }}</span>{{ lines[v.index]!.text }}
            </td>
          </tr>
        </template>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.diff {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.diff__stats {
  display: flex;
  gap: 12px;
  margin-bottom: 6px;
  font-size: 0.75rem;
}
.diff__plus {
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
.diff__minus {
  color: rgb(var(--v-theme-error, 176, 0, 32));
}
.diff__same {
  margin: 0;
  opacity: 0.6;
}
.diff__table {
  width: 100%;
  border-collapse: collapse;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.75rem;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.diff__num {
  width: 1%;
  padding: 0 6px;
  text-align: right;
  white-space: nowrap;
  opacity: 0.45;
  user-select: none;
}
.diff__text {
  padding: 0 8px;
  white-space: pre-wrap;
  word-break: break-word;
}
.diff__sign {
  display: inline-block;
  width: 1em;
  opacity: 0.7;
}
.diff__line--added {
  background: rgba(var(--v-theme-success, 76, 175, 80), 0.14);
}
.diff__line--removed {
  background: rgba(var(--v-theme-error, 176, 0, 32), 0.12);
}
.diff__gap td {
  padding: 2px 8px;
  font-family: inherit;
  text-align: center;
  opacity: 0.55;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.04);
}
</style>
