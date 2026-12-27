<script setup lang="ts">
import { ref } from 'vue'
const outside = ref(0)
const visible = ref(false)
const size = ref({ w: 0, h: 0 })
const scrollTop = ref(0)
const swipe = ref('–')
const mutations = ref(0)
const text = ref('Edit me')

function onResize() {
  size.value = { w: window.innerWidth, h: window.innerHeight }
}
</script>

<template>
  <v-row density="compact">
    <v-col cols="12" md="6">
      <v-card v-ripple border flat class="pa-4" title="v-ripple" text="Click for ripple effect" />
    </v-col>
    <v-col cols="12" md="6">
      <v-card v-click-outside="() => outside++" border flat class="pa-4" title="v-click-outside" :text="`Clicked outside ${outside}×`" />
    </v-col>
    <v-col cols="12" md="6">
      <v-card v-resize="onResize" border flat class="pa-4" title="v-resize" :text="`Window ${size.w} × ${size.h}`" />
    </v-col>
    <v-col cols="12" md="6">
      <v-card border flat class="pa-4" title="v-scroll (self)">
        <div v-scroll.self="(e: Event) => (scrollTop = (e.target as HTMLElement).scrollTop)" style="height: 60px; overflow-y: auto">
          <div style="height: 200px">scrollTop: {{ scrollTop }}</div>
        </div>
      </v-card>
    </v-col>
    <v-col cols="12" md="6">
      <v-card
        v-touch="{ left: () => (swipe = 'left'), right: () => (swipe = 'right'), up: () => (swipe = 'up'), down: () => (swipe = 'down') }"
        border
        flat
        class="pa-4"
        title="v-touch"
        :text="`Last swipe: ${swipe}`"
      />
    </v-col>
    <v-col cols="12" md="6">
      <v-card v-tooltip:top="'Tooltip via directive'" border flat class="pa-4" title="v-tooltip" text="Hover me" />
    </v-col>
    <v-col cols="12" md="6">
      <v-card border flat class="pa-4" title="v-mutate" :text="`Mutations: ${mutations}`">
        <div v-mutate="() => mutations++" contenteditable="true" class="border rounded pa-2">{{ text }}</div>
      </v-card>
    </v-col>
    <v-col cols="12" md="6">
      <v-card v-intersect="(isIntersecting: boolean) => (visible = isIntersecting)" border flat class="pa-4" title="v-intersect" :text="visible ? 'Visible' : 'Hidden'" />
    </v-col>
  </v-row>
</template>
