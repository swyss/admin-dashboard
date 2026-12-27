<script setup lang="ts">
import { ref } from 'vue'
const model = ref<number | null>(null)
</script>

<template>
  <v-sheet max-width="520" border rounded>
    <v-slide-group v-model="model" show-arrows class="pa-2">
      <v-slide-group-item v-for="n in 12" :key="n" v-slot="{ isSelected, toggle }">
        <v-btn :color="isSelected ? 'primary' : undefined" class="ma-1" rounded @click="toggle">Item {{ n }}</v-btn>
      </v-slide-group-item>
    </v-slide-group>
  </v-sheet>
</template>
