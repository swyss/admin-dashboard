<script setup lang="ts">
import { demoImage } from '../demo-assets'
// CC0 sample from MDN (requires internet access)
const src = 'https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4'
</script>

<template>
  <v-video :src="src" :image="demoImage(4)" max-width="560" aspect-ratio="16/9" rounded="lg" />
</template>
