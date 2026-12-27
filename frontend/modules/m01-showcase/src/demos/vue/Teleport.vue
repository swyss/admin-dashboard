<script setup lang="ts">
import { ref } from 'vue'
const open = ref(false)
</script>

<template>
  <v-btn @click="open = !open">{{ open ? 'Close' : 'Open' }} teleported panel</v-btn>
  <Teleport to="body">
    <div v-if="open" class="demo-teleport elevation-8 rounded-lg pa-4 bg-surface">
      Rendered in &lt;body&gt; via &lt;Teleport&gt;
      <v-btn size="small" class="ms-2" @click="open = false">×</v-btn>
    </div>
  </Teleport>
</template>

<style scoped>
.demo-teleport {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 3000;
}
</style>
