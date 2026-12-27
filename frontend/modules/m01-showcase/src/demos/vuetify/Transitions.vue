<script setup lang="ts">
import { ref } from 'vue'
const show = ref(true)
const transitions = [
  'v-fade-transition',
  'v-scale-transition',
  'v-slide-x-transition',
  'v-slide-x-reverse-transition',
  'v-slide-y-transition',
  'v-slide-y-reverse-transition',
  'v-scroll-x-transition',
  'v-scroll-x-reverse-transition',
  'v-scroll-y-transition',
  'v-scroll-y-reverse-transition',
  'v-expand-transition',
  'v-expand-x-transition',
  'v-expand-both-transition',
  'v-dialog-transition',
  'v-dialog-top-transition',
  'v-dialog-bottom-transition',
  'v-fab-transition',
]
</script>

<template>
  <v-btn color="primary" class="mb-4" @click="show = !show">Toggle all</v-btn>
  <div class="d-flex flex-wrap ga-3">
    <div v-for="t in transitions" :key="t" style="width: 150px; height: 84px">
      <div class="text-label-small mb-1">{{ t.replace('v-', '').replace('-transition', '') }}</div>
      <component :is="t">
        <v-sheet v-if="show" color="primary" height="48" width="140" rounded class="overflow-hidden" />
      </component>
    </div>
  </div>
  <!-- Explicit tags for reference -->
  <template v-if="false">
    <v-fade-transition /><v-scale-transition /><v-slide-x-transition /><v-slide-x-reverse-transition />
    <v-slide-y-transition /><v-slide-y-reverse-transition /><v-scroll-x-transition /><v-scroll-x-reverse-transition />
    <v-scroll-y-transition /><v-scroll-y-reverse-transition /><v-expand-transition /><v-expand-x-transition />
    <v-expand-both-transition /><v-dialog-transition /><v-dialog-top-transition /><v-dialog-bottom-transition />
    <v-fab-transition />
  </template>
</template>
