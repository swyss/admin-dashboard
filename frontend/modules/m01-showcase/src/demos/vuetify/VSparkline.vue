<script setup lang="ts">
const values = [3, 6, 4, 8, 7, 12, 9, 14, 11, 16, 13, 18]
</script>

<template>
  <div class="d-flex flex-wrap ga-6" style="max-width: 720px">
    <v-sparkline :model-value="values" color="primary" line-width="2" smooth auto-draw height="80" style="max-width: 320px" />
    <v-sparkline :model-value="values" type="bar" color="secondary" height="80" style="max-width: 320px" />
  </div>
</template>
