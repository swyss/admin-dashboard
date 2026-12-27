<script setup lang="ts">
import { demoImage } from '../demo-assets'
</script>

<template>
  <div class="d-flex flex-wrap ga-4">
    <v-img :src="demoImage(1)" width="260" aspect-ratio="16/9" cover rounded="lg" />
    <v-img :src="demoImage(5)" width="260" aspect-ratio="16/9" cover rounded="lg" gradient="to top, rgba(0,0,0,.6), transparent">
      <div class="text-white pa-3 fill-height d-flex align-end">With gradient overlay</div>
    </v-img>
  </div>
</template>
