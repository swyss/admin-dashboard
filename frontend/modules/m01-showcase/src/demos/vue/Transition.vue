<script setup lang="ts">
import { ref } from 'vue'
const show = ref(true)
</script>

<template>
  <v-btn @click="show = !show">Toggle</v-btn>
  <Transition name="demo-fade">
    <p v-if="show" class="mt-4">Native Vue &lt;Transition&gt; with CSS classes</p>
  </Transition>
</template>

<style scoped>
.demo-fade-enter-active,
.demo-fade-leave-active {
  transition: all 0.4s ease;
}
.demo-fade-enter-from,
.demo-fade-leave-to {
  opacity: 0;
  transform: translateX(24px);
}
</style>
