<script setup lang="ts">
import { ref } from 'vue'
let next = 6
const items = ref([1, 2, 3, 4, 5])
const insert = () => items.value.splice(Math.floor(Math.random() * (items.value.length + 1)), 0, next++)
const remove = (n: number) => (items.value = items.value.filter((i) => i !== n))
const shuffle = () => (items.value = [...items.value].sort(() => Math.random() - 0.5))
</script>

<template>
  <div class="d-flex ga-2 mb-4">
    <v-btn @click="insert">Insert</v-btn>
    <v-btn @click="shuffle">Shuffle</v-btn>
  </div>
  <TransitionGroup name="demo-list" tag="div" class="d-flex flex-wrap ga-2">
    <v-chip v-for="n in items" :key="n" closable @click:close="remove(n)">{{ n }}</v-chip>
  </TransitionGroup>
</template>

<style scoped>
.demo-list-move,
.demo-list-enter-active,
.demo-list-leave-active {
  transition: all 0.4s ease;
}
.demo-list-enter-from,
.demo-list-leave-to {
  opacity: 0;
  transform: translateY(20px);
}
.demo-list-leave-active {
  position: absolute;
}
</style>
