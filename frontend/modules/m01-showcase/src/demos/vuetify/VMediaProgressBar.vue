<script setup lang="ts">
import { ref } from 'vue'
const position = ref(35)
</script>

<template>
  <v-media-progress-bar v-model="position" :max="120" :buffer="70" :chapters="[{ title: 'Intro', start: 0 }, { title: 'Main', start: 30 }, { title: 'Outro', start: 100 }]" style="max-width: 520px" />
  <div>{{ position.toFixed(0) }} s</div>
</template>
