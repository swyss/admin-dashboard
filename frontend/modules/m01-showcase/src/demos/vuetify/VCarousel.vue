<script setup lang="ts">
import { demoImage } from '../demo-assets'
</script>

<template>
  <v-carousel height="240" show-arrows="hover" cycle hide-delimiter-background style="max-width: 560px">
    <v-carousel-item v-for="n in 4" :key="n" :src="demoImage(n * 2)" cover>
      <div class="d-flex fill-height align-end pa-4 text-white text-title-large">Slide {{ n }}</div>
    </v-carousel-item>
  </v-carousel>
</template>
