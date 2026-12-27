<script setup lang="ts">
import { computed } from 'vue'
import { formatNumber } from '../utils/math'

/**
 * Sign conventions (all kW):
 * - pv:      production, >= 0
 * - grid:    > 0 import from grid, < 0 export to grid
 * - battery: > 0 charging, < 0 discharging
 * - load:    consumption, >= 0
 */
const props = withDefaults(
  defineProps<{
    pv: number
    grid: number
    battery: number
    load: number
    soc?: number | null
    labels?: { pv: string; grid: string; battery: string; load: string }
    size?: number
    threshold?: number
  }>(),
  {
    soc: null,
    labels: () => ({ pv: 'PV', grid: 'Grid', battery: 'Battery', load: 'Load' }),
    size: 320,
    threshold: 0.05,
  },
)

interface FlowLine {
  key: 'pv' | 'grid' | 'battery' | 'load'
  x: number
  y: number
  power: number
  /** true = energy flows towards the hub */
  inbound: boolean
}

const HUB = { x: 150, y: 150 }
const BOX = { w: 88, h: 44 }

const nodes = computed<FlowLine[]>(() => [
  { key: 'pv', x: 150, y: 46, power: props.pv, inbound: props.pv > 0 },
  { key: 'grid', x: 50, y: 150, power: props.grid, inbound: props.grid > 0 },
  { key: 'battery', x: 150, y: 254, power: props.battery, inbound: props.battery < 0 },
  { key: 'load', x: 250, y: 150, power: props.load, inbound: false },
])

const active = (n: FlowLine) => Math.abs(n.power) > props.threshold

/** Direction marker in the middle of the connection, pointing along the flow. */
function arrow(n: FlowLine): string {
  const mx = (n.x + HUB.x) / 2
  const my = (n.y + HUB.y) / 2
  const towardsHub = Math.atan2(HUB.y - n.y, HUB.x - n.x)
  const angle = ((n.inbound ? towardsHub : towardsHub + Math.PI) * 180) / Math.PI
  return `translate(${mx} ${my}) rotate(${angle})`
}

const summary = computed(
  () =>
    `PV ${formatNumber(props.pv)} kW, grid ${formatNumber(props.grid)} kW, battery ${formatNumber(props.battery)} kW, load ${formatNumber(props.load)} kW`,
)
</script>

<template>
  <figure class="energy-flow" :aria-label="summary" role="img">
    <svg viewBox="0 0 300 300" :width="size" :height="size">
      <g v-for="n in nodes" :key="n.key" :class="active(n) ? 'energy-flow__link--active' : 'energy-flow__link'">
        <line :x1="n.x" :y1="n.y" :x2="HUB.x" :y2="HUB.y" />
        <path v-if="active(n)" :transform="arrow(n)" d="M -5 -5 L 2 0 L -5 5" class="energy-flow__arrow" />
      </g>
      <circle :cx="HUB.x" :cy="HUB.y" r="4" class="energy-flow__hub" />

      <g
        v-for="n in nodes"
        :key="`node-${n.key}`"
        :transform="`translate(${n.x - BOX.w / 2} ${n.y - BOX.h / 2})`"
        :class="{ 'energy-flow__node--idle': !active(n) }"
      >
        <rect :width="BOX.w" :height="BOX.h" rx="4" class="energy-flow__node" />
        <text :x="BOX.w / 2" y="16" text-anchor="middle" class="energy-flow__label">
          {{ labels[n.key] }}<tspan v-if="n.key === 'battery' && soc !== null"> · {{ formatNumber(soc, 0) }} %</tspan>
        </text>
        <text :x="BOX.w / 2" y="34" text-anchor="middle" class="energy-flow__value">
          {{ formatNumber(Math.abs(n.power), 1) }}<tspan class="energy-flow__unit" dx="2">kW</tspan>
        </text>
      </g>
    </svg>
  </figure>
</template>

<style scoped>
.energy-flow {
  margin: 0;
  display: inline-block;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.energy-flow__link line {
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.15);
  stroke-width: 1.5;
  stroke-dasharray: 3 3;
}
.energy-flow__link--active line {
  stroke: rgb(var(--v-theme-primary, 25, 118, 210));
  stroke-width: 2;
}
.energy-flow__arrow {
  fill: none;
  stroke: rgb(var(--v-theme-primary, 25, 118, 210));
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.energy-flow__hub {
  fill: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.5);
}
.energy-flow__node {
  fill: rgb(var(--v-theme-surface, 255, 255, 255));
  stroke: rgba(var(--v-theme-on-surface, 0, 0, 0), 0.25);
  stroke-width: 1;
}
.energy-flow__node--idle {
  opacity: 0.55;
}
.energy-flow__label {
  font-size: 10px;
  fill: currentColor;
  opacity: 0.65;
}
.energy-flow__value {
  font-size: 14px;
  font-weight: 600;
  fill: currentColor;
  font-variant-numeric: tabular-nums;
}
.energy-flow__unit {
  font-size: 9px;
  font-weight: 400;
  opacity: 0.6;
}
</style>
