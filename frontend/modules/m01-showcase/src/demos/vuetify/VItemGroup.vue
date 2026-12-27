<script setup lang="ts">
import { ref } from 'vue'
const selection = ref<number[]>([])
</script>

<template>
  <v-item-group v-model="selection" multiple class="d-flex ga-3">
    <v-item v-for="n in 4" :key="n" v-slot="{ isSelected, toggle }" :value="n">
      <v-card :color="isSelected ? 'primary' : undefined" width="96" height="72" border class="d-flex align-center justify-center" @click="toggle">
        <v-icon :icon="isSelected ? 'mdi-check-circle' : 'mdi-circle-outline'" />
      </v-card>
    </v-item>
  </v-item-group>
  <div class="mt-2">Selected: {{ selection }}</div>
</template>
