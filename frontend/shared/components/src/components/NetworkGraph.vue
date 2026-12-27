<script setup lang="ts">
import {
  forceCenter,
  forceCollide,
  forceLink,
  forceManyBody,
  forceSimulation,
  type Simulation,
  type SimulationLinkDatum,
  type SimulationNodeDatum,
} from 'd3-force'
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import type { NetworkLink, NetworkNode } from '../types'
import { clamp } from '../utils/math'

const props = withDefaults(
  defineProps<{
    nodes: NetworkNode[]
    links: NetworkLink[]
    height?: number
    linkDistance?: number
    charge?: number
    showLabels?: boolean
    label?: string
  }>(),
  { height: 380, linkDistance: 70, charge: -220, showLabels: true, label: 'Network graph' },
)

const emit = defineEmits<{ nodeClick: [NetworkNode] }>()

interface SimNode extends SimulationNodeDatum, NetworkNode {}
type SimLink = SimulationLinkDatum<SimNode> & { weight: number }

const PALETTE = ['#1e88e5', '#43a047', '#fb8c00', '#8e24aa', '#e53935', '#00acc1', '#6d4c41', '#3949ab']
const W = 600

const simNodes = shallowRef<SimNode[]>([])
const simLinks = shallowRef<SimLink[]>([])
const frame = ref(0) // bumped on every tick to re-render
const selected = ref<string | null>(null)
let simulation: Simulation<SimNode, SimLink> | null = null

const groups = computed(() => [...new Set(props.nodes.map((n) => n.group ?? 'default'))])
const colorOf = (n: NetworkNode) => PALETTE[groups.value.indexOf(n.group ?? 'default') % PALETTE.length]
const radiusOf = (n: NetworkNode) => clamp(n.size ?? 8, 4, 30)

function build(): void {
  simulation?.stop()
  const ids = new Set(props.nodes.map((n) => n.id))
  // Preserve positions of existing nodes for smooth updates
  const previous = new Map(simNodes.value.map((n) => [n.id, n]))
  const nodes: SimNode[] = props.nodes.map((n) => {
    const p = previous.get(n.id)
    return { ...n, x: p?.x, y: p?.y, vx: p?.vx, vy: p?.vy }
  })
  const links: SimLink[] = props.links
    .filter((l) => ids.has(l.source) && ids.has(l.target))
    .map((l) => ({ source: l.source, target: l.target, weight: l.weight ?? 1 }))

  simulation = forceSimulation<SimNode, SimLink>(nodes)
    .force(
      'link',
      forceLink<SimNode, SimLink>(links)
        .id((d) => d.id)
        .distance(props.linkDistance),
    )
    .force('charge', forceManyBody().strength(props.charge))
    .force('center', forceCenter(W / 2, props.height / 2))
    .force('collide', forceCollide<SimNode>().radius((d) => radiusOf(d) + 4))
    .on('tick', () => {
      frame.value++
    })

  simNodes.value = nodes
  simLinks.value = links
}

watch(() => [props.nodes, props.links, props.linkDistance, props.charge, props.height], build, { immediate: true, deep: true })
onBeforeUnmount(() => simulation?.stop())

// -----------------------------------------------------------------------------
// Zoom & pan via viewBox
// -----------------------------------------------------------------------------
const view = ref({ x: 0, y: 0, k: 1 })
const viewBox = computed(() => {
  const w = W / view.value.k
  const h = props.height / view.value.k
  return `${view.value.x + (W - w) / 2} ${view.value.y + (props.height - h) / 2} ${w} ${h}`
})
const svgRef = ref<SVGSVGElement | null>(null)

function onWheel(e: WheelEvent): void {
  view.value.k = clamp(view.value.k * (e.deltaY < 0 ? 1.1 : 0.9), 0.3, 4)
}

function toSvgPoint(e: PointerEvent): { x: number; y: number } {
  const ctm = svgRef.value?.getScreenCTM()
  if (!ctm) return { x: 0, y: 0 }
  const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(ctm.inverse())
  return { x: p.x, y: p.y }
}

let dragNode: SimNode | null = null
let panStart: { x: number; y: number; vx: number; vy: number } | null = null

function onNodeDown(n: SimNode, e: PointerEvent): void {
  e.stopPropagation()
  dragNode = n
  selected.value = n.id
  svgRef.value?.setPointerCapture?.(e.pointerId)
  simulation?.alphaTarget(0.3).restart()
  const p = toSvgPoint(e)
  n.fx = p.x
  n.fy = p.y
}

function onBackgroundDown(e: PointerEvent): void {
  panStart = { x: e.clientX, y: e.clientY, vx: view.value.x, vy: view.value.y }
  svgRef.value?.setPointerCapture?.(e.pointerId)
}

function onPointerMove(e: PointerEvent): void {
  if (dragNode) {
    const p = toSvgPoint(e)
    dragNode.fx = p.x
    dragNode.fy = p.y
  } else if (panStart && svgRef.value) {
    const scale = W / view.value.k / svgRef.value.clientWidth
    view.value.x = panStart.vx - (e.clientX - panStart.x) * scale
    view.value.y = panStart.vy - (e.clientY - panStart.y) * scale
  }
}

function onPointerUp(e: PointerEvent): void {
  if (dragNode) {
    dragNode.fx = null
    dragNode.fy = null
    simulation?.alphaTarget(0)
    emit('nodeClick', props.nodes.find((n) => n.id === dragNode!.id)!)
  }
  dragNode = null
  panStart = null
  svgRef.value?.releasePointerCapture?.(e.pointerId)
}

function onNodeKey(n: SimNode, e: KeyboardEvent): void {
  if (e.key !== 'Enter' && e.key !== ' ') return
  e.preventDefault()
  selected.value = n.id
  emit('nodeClick', props.nodes.find((x) => x.id === n.id)!)
}

function resetView(): void {
  view.value = { x: 0, y: 0, k: 1 }
}
defineExpose({ resetView })

const neighbours = computed(() => {
  const set = new Set<string>()
  if (!selected.value) return set
  for (const l of simLinks.value) {
    const s = (l.source as SimNode).id
    const t = (l.target as SimNode).id
    if (s === selected.value) set.add(t)
    if (t === selected.value) set.add(s)
  }
  return set
})
const isLinkActive = (l: SimLink) =>
  selected.value !== null && ((l.source as SimNode).id === selected.value || (l.target as SimNode).id === selected.value)
</script>

<template>
  <figure class="network">
    <svg
      ref="svgRef"
      :viewBox="viewBox"
      :height="height"
      width="100%"
      role="img"
      :aria-label="`${label}: ${nodes.length} nodes, ${links.length} links`"
      :data-frame="frame"
      @wheel.prevent="onWheel"
      @pointerdown="onBackgroundDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerUp"
    >
      <line
        v-for="(l, i) in simLinks"
        :key="i"
        :x1="(l.source as SimNode).x"
        :y1="(l.source as SimNode).y"
        :x2="(l.target as SimNode).x"
        :y2="(l.target as SimNode).y"
        :stroke-width="Math.min(6, 1 + l.weight)"
        class="network__link"
        :class="{ 'network__link--active': isLinkActive(l) }"
      />
      <g
        v-for="n in simNodes"
        :key="n.id"
        :transform="`translate(${n.x ?? 0} ${n.y ?? 0})`"
        class="network__node"
        :class="{ 'network__node--dim': selected && selected !== n.id && !neighbours.has(n.id) }"
        tabindex="0"
        role="button"
        :aria-label="n.label"
        @pointerdown="onNodeDown(n, $event)"
        @keydown="onNodeKey(n, $event)"
      >
        <circle :r="radiusOf(n)" :fill="colorOf(n)" :class="{ 'network__circle--selected': selected === n.id }" />
        <text v-if="showLabels" :y="radiusOf(n) + 11" text-anchor="middle" class="network__label">{{ n.label }}</text>
        <title>{{ n.label }}{{ n.group ? ` (${n.group})` : '' }}</title>
      </g>
    </svg>
    <figcaption class="network__legend">
      <span v-for="(g, i) in groups" :key="g" class="network__legend-item">
        <span class="network__swatch" :style="{ background: PALETTE[i % PALETTE.length] }" />{{ g }}
      </span>
    </figcaption>
  </figure>
</template>

<style scoped>
.network {
  margin: 0;
  width: 100%;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.network svg {
  touch-action: none;
  cursor: grab;
  display: block;
}
.network__link {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
}
.network__link--active {
  stroke: rgb(var(--v-theme-primary, 25, 118, 210));
}
.network__node {
  cursor: pointer;
  outline: none;
  transition: opacity 0.2s;
}
.network__node circle {
  stroke: rgb(var(--v-theme-surface, 255, 255, 255));
  stroke-width: 2;
}
.network__node:focus-visible circle,
.network__circle--selected {
  stroke: rgb(var(--v-theme-on-surface, 0, 0, 0));
  stroke-width: 3;
}
.network__node--dim {
  opacity: 0.25;
}
.network__label {
  font-size: 10px;
  fill: currentColor;
  pointer-events: none;
}
.network__legend {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  font-size: 0.8rem;
  margin-top: 6px;
}
.network__legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.network__swatch {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}
</style>
