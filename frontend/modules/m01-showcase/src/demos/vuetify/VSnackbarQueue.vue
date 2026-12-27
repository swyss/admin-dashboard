<script setup lang="ts">
import { ref } from 'vue'
const queue = ref<{ text: string; color: string }[]>([])
let count = 0
function push() {
  count++
  queue.value.push({ text: `Notification ${count}`, color: ['success', 'info', 'warning'][count % 3]! })
}
</script>

<template>
  <v-btn color="primary" @click="push">Queue notification</v-btn>
  <v-snackbar-queue v-model="queue" timeout="2500" closable />
</template>
