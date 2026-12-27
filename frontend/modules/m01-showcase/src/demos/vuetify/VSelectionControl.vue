<script setup lang="ts">
import { ref } from 'vue'
const picked = ref(['a'])
</script>

<template>
  <v-selection-control-group v-model="picked" multiple>
    <v-selection-control v-for="v in ['a', 'b', 'c']" :key="v" :value="v" :label="`Option ${v}`" type="checkbox" true-icon="mdi-checkbox-marked" false-icon="mdi-checkbox-blank-outline" />
  </v-selection-control-group>
  <div>{{ picked }}</div>
</template>
