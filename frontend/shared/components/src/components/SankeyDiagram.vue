<script setup lang="ts">
import { sankey, sankeyJustify, sankeyLinkHorizontal, type SankeyLink, type SankeyNode } from 'd3-sankey'
import { computed, ref } from 'vue'
import { useElementSize } from '../composables/useElementSize'
import type { SankeyLinkInput, SankeyNodeInput } from '../types'
import { resolveColor } from '../utils/color'
import { formatNumber } from '../utils/math'

const props = withDefaults(
  defineProps<{
    nodes: SankeyNodeInput[]
    links: SankeyLinkInput[]
    height?: number
    nodeWidth?: number
    nodePadding?: number
    unit?: string
    decimals?: number
    label?: string
  }>(),
  { height: 320, nodeWidth: 14, nodePadding: 16, unit: '', decimals: 1, label: 'Sankey diagram' },
)

type Node = SankeyNode<SankeyNodeInput, SankeyLinkInput>
type Link = SankeyLink<SankeyNodeInput, SankeyLinkInput>

const PALETTE = ['#1e88e5', '#43a047', '#fb8c00', '#8e24aa', '#e53935', '#00acc1', '#6d4c41', '#3949ab']
const container = ref<HTMLElement | null>(null)
const { width } = useElementSize(container)
const hovered = ref<string | null>(null)

const MARGIN = { left: 4, right: 4, top: 8, bottom: 8 }
const LABEL_SPACE = 110

const layout = computed(() => {
  const ids = new Set(props.nodes.map((n) => n.id))
  // Drop links to unknown nodes and non-positive values instead of throwing.
  const validLinks = props.links.filter((l) => ids.has(l.source) && ids.has(l.target) && l.value > 0)
  const generator = sankey<SankeyNodeInput, SankeyLinkInput>()
    .nodeId((d) => d.id)
    .nodeWidth(props.nodeWidth)
    .nodePadding(props.nodePadding)
    .nodeAlign(sankeyJustify)
    .extent([
      [MARGIN.left + LABEL_SPACE, MARGIN.top],
      [Math.max(width.value - MARGIN.right - LABEL_SPACE, MARGIN.left + LABEL_SPACE + 50), props.height - MARGIN.bottom],
    ])
  try {
    return generator({ nodes: props.nodes.map((n) => ({ ...n })), links: validLinks.map((l) => ({ ...l })) })
  } catch {
    // Circular links are not supported by d3-sankey.
    return { nodes: [] as Node[], links: [] as Link[] }
  }
})

const colorOf = (n: Node) => resolveColor(n.color ?? PALETTE[(n.index ?? 0) % PALETTE.length])
const linkPath = sankeyLinkHorizontal()
const nodeOf = (n: Node | string | number) => n as Node
const linkKey = (l: Link) => `${nodeOf(l.source).id}->${nodeOf(l.target).id}`

const isDimmed = (l: Link) =>
  hovered.value !== null && nodeOf(l.source).id !== hovered.value && nodeOf(l.target).id !== hovered.value && linkKey(l) !== hovered.value
const isLeft = (n: Node) => (n.x0 ?? 0) < width.value / 2
</script>

<template>
  <figure ref="container" class="sankey">
    <svg :width="width" :height="height" role="img" :aria-label="label" @pointerleave="hovered = null">
      <g class="sankey__links">
        <path
          v-for="l in layout.links"
          :key="linkKey(l)"
          :d="linkPath(l) ?? ''"
          :stroke="colorOf(nodeOf(l.source))"
          :stroke-width="Math.max(1, l.width ?? 1)"
          class="sankey__link"
          :class="{ 'sankey__link--dim': isDimmed(l) }"
          @pointerenter="hovered = linkKey(l)"
        >
          <title>
            {{ nodeOf(l.source).name }} → {{ nodeOf(l.target).name }}: {{ formatNumber(l.value, decimals) }} {{ unit }}
          </title>
        </path>
      </g>
      <g v-for="n in layout.nodes" :key="n.id" class="sankey__node" @pointerenter="hovered = n.id">
        <rect
          :x="n.x0"
          :y="n.y0"
          :width="(n.x1 ?? 0) - (n.x0 ?? 0)"
          :height="Math.max(1, (n.y1 ?? 0) - (n.y0 ?? 0))"
          :fill="colorOf(n)"
          rx="2"
        >
          <title>{{ n.name }}: {{ formatNumber(n.value ?? 0, decimals) }} {{ unit }}</title>
        </rect>
        <text
          :x="isLeft(n) ? (n.x0 ?? 0) - 6 : (n.x1 ?? 0) + 6"
          :y="((n.y0 ?? 0) + (n.y1 ?? 0)) / 2"
          :text-anchor="isLeft(n) ? 'end' : 'start'"
          dominant-baseline="middle"
          class="sankey__label"
        >
          {{ n.name }}
          <tspan class="sankey__value">{{ formatNumber(n.value ?? 0, decimals) }} {{ unit }}</tspan>
        </text>
      </g>
    </svg>
  </figure>
</template>

<style scoped>
.sankey {
  margin: 0;
  width: 100%;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.sankey__link {
  fill: none;
  stroke-opacity: 0.35;
  transition: stroke-opacity 0.2s;
  cursor: pointer;
}
.sankey__link:hover {
  stroke-opacity: 0.6;
}
.sankey__link--dim {
  stroke-opacity: 0.08;
}
.sankey__node {
  cursor: pointer;
}
.sankey__label {
  font-size: 11px;
  fill: currentColor;
}
.sankey__value {
  opacity: 0.6;
  font-size: 10px;
}
</style>
