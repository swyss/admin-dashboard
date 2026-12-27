<script setup lang="ts">
import { computed } from 'vue'
import { renderMarkdown } from '../utils/markdown'

const props = withDefaults(defineProps<{ source: string; emptyLabel?: string }>(), { emptyLabel: 'Empty' })
// Raw HTML is disabled in the renderer: the output contains only generated markup
const html = computed(() => renderMarkdown(props.source))
</script>

<template>
  <!-- eslint-disable-next-line vue/no-v-html -->
  <article v-if="source.trim()" class="mdview" data-testid="markdown-view" v-html="html" />
  <p v-else class="mdview__empty">{{ emptyLabel }}</p>
</template>

<style scoped>
.mdview {
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
  font-size: 0.9375rem;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
.mdview__empty {
  margin: 0;
  opacity: 0.6;
}
.mdview :deep(h1),
.mdview :deep(h2),
.mdview :deep(h3) {
  margin: 1.2em 0 0.4em;
  font-weight: 600;
  line-height: 1.3;
}
.mdview :deep(h1) {
  font-size: 1.5rem;
}
.mdview :deep(h2) {
  padding-bottom: 2px;
  font-size: 1.25rem;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.mdview :deep(h3) {
  font-size: 1.0625rem;
}
.mdview :deep(:first-child) {
  margin-top: 0;
}
.mdview :deep(p),
.mdview :deep(ul),
.mdview :deep(ol),
.mdview :deep(pre),
.mdview :deep(blockquote),
.mdview :deep(table) {
  margin: 0 0 0.8em;
}
.mdview :deep(ul),
.mdview :deep(ol) {
  padding-left: 1.5em;
}
.mdview :deep(.md-task-item) {
  list-style: none;
  margin-left: -1.3em;
}
.mdview :deep(a) {
  color: rgb(var(--v-theme-primary, 25, 118, 210));
}
.mdview :deep(code) {
  padding: 1px 4px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.85em;
  border-radius: 3px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.mdview :deep(pre) {
  padding: 10px 12px;
  overflow-x: auto;
  border-radius: 4px;
  background: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.06);
}
.mdview :deep(pre code) {
  padding: 0;
  background: none;
}
.mdview :deep(blockquote) {
  padding: 2px 12px;
  border-left: 3px solid rgba(var(--v-theme-primary, 25, 118, 210), 0.5);
  opacity: 0.85;
}
.mdview :deep(table) {
  border-collapse: collapse;
}
.mdview :deep(th),
.mdview :deep(td) {
  padding: 4px 10px;
  border: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.mdview :deep(hr) {
  border: 0;
  border-top: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
</style>
