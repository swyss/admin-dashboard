<script setup lang="ts">
import { demoImage } from '../demo-assets'
</script>

<template>
  <v-parallax :src="demoImage(7, 1600, 900)" height="240" style="max-width: 720px">
    <div class="d-flex flex-column fill-height justify-center align-center text-white">
      <div class="text-headline-medium">Parallax</div>
      <div>Scroll the page to see the effect</div>
    </div>
  </v-parallax>
</template>
