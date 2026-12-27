<script setup lang="ts">
import { computed, ref } from 'vue'
import type { FileEntry } from '../types'

interface Folder {
  name: string
  path: string
  folders: Folder[]
  files: FileEntry[]
}

const props = withDefaults(
  defineProps<{
    files: readonly FileEntry[]
    selected?: string | null
    rootLabel?: string
    emptyLabel?: string
  }>(),
  { selected: null, rootLabel: 'All', emptyLabel: 'No files' },
)
const emit = defineEmits<{ select: [path: string] }>()
const collapsed = ref<Set<string>>(new Set())

const tree = computed<Folder>(() => {
  const root: Folder = { name: props.rootLabel, path: '', folders: [], files: [] }
  for (const file of props.files) {
    const parts = file.path.split('/')
    let node = root
    for (const part of parts.slice(0, -1)) {
      const path = node.path ? `${node.path}/${part}` : part
      let child = node.folders.find((f) => f.name === part)
      if (!child) {
        child = { name: part, path, folders: [], files: [] }
        node.folders.push(child)
      }
      node = child
    }
    node.files.push(file)
  }
  const sort = (f: Folder): void => {
    f.folders.sort((a, b) => a.name.localeCompare(b.name))
    f.files.sort((a, b) => Number(!!b.pinned) - Number(!!a.pinned) || label(a).localeCompare(label(b)))
    f.folders.forEach(sort)
  }
  sort(root)
  return root
})
const label = (f: FileEntry) => f.title || f.path.split('/').at(-1)!.replace(/\.md$/i, '')

// Flattened rows keep the template simple and the DOM small
const rows = computed(() => {
  const out: { kind: 'folder' | 'file'; depth: number; path: string; text: string; pinned?: boolean; count?: number }[] = []
  const count = (f: Folder): number => f.files.length + f.folders.reduce((s, c) => s + count(c), 0)
  const walk = (folder: Folder, depth: number): void => {
    for (const sub of folder.folders) {
      out.push({ kind: 'folder', depth, path: sub.path, text: sub.name, count: count(sub) })
      if (!collapsed.value.has(sub.path)) walk(sub, depth + 1)
    }
    for (const file of folder.files) out.push({ kind: 'file', depth, path: file.path, text: label(file), pinned: file.pinned })
  }
  walk(tree.value, 0)
  return out
})
function toggle(path: string): void {
  const next = new Set(collapsed.value)
  if (next.has(path)) next.delete(path)
  else next.add(path)
  collapsed.value = next
}
</script>

<template>
  <p v-if="!files.length" class="ftree__empty">{{ emptyLabel }}</p>
  <ul v-else class="ftree" role="tree">
    <li
      v-for="r in rows"
      :key="`${r.kind}:${r.path}`"
      role="treeitem"
      :aria-selected="r.kind === 'file' && r.path === selected"
      :aria-expanded="r.kind === 'folder' ? !collapsed.has(r.path) : undefined"
    >
      <button
        type="button"
        class="ftree__row"
        :class="{ 'ftree__row--selected': r.kind === 'file' && r.path === selected, 'ftree__row--folder': r.kind === 'folder' }"
        :style="{ paddingLeft: `${6 + r.depth * 16}px` }"
        :data-testid="r.kind === 'file' ? `file-${r.path}` : `folder-${r.path}`"
        @click="r.kind === 'folder' ? toggle(r.path) : emit('select', r.path)"
      >
        <span
          class="mdi ftree__icon"
          :class="r.kind === 'folder' ? (collapsed.has(r.path) ? 'mdi-folder-outline' : 'mdi-folder-open-outline') : 'mdi-file-document-outline'"
          aria-hidden="true"
        />
        <span class="ftree__text">{{ r.text }}</span>
        <span v-if="r.pinned" class="mdi mdi-pin ftree__pin" aria-label="pinned" />
        <span v-if="r.kind === 'folder'" class="ftree__count">{{ r.count }}</span>
      </button>
    </li>
  </ul>
</template>

<style scoped>
.ftree {
  margin: 0;
  padding: 0;
  list-style: none;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.875rem;
}
.ftree__empty {
  margin: 0;
  opacity: 0.6;
}
.ftree__row {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  padding: 4px 6px;
  font: inherit;
  color: inherit;
  text-align: left;
  background: none;
  border: 0;
  border-radius: 4px;
  cursor: pointer;
}
.ftree__row:hover {
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.05);
}
.ftree__row--selected {
  background: rgba(var(--v-theme-primary, 25, 118, 210), 0.12) !important;
}
.ftree__row--folder {
  font-weight: 500;
}
.ftree__icon {
  font-size: 17px;
  opacity: 0.65;
}
.ftree__text {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.ftree__pin {
  font-size: 13px;
  opacity: 0.55;
}
.ftree__count {
  font-size: 0.6875rem;
  opacity: 0.5;
}
</style>
