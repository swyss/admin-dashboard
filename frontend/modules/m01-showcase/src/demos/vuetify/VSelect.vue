<script setup lang="ts">
import { ref } from 'vue'
const site = ref('Zürich')
const tags = ref(['PV'])
</script>

<template>
  <div style="max-width: 420px">
    <v-select v-model="site" label="Site" :items="['Zürich', 'Bern', 'Basel', 'Luzern']" />
    <v-select v-model="tags" label="Assets" :items="['PV', 'Battery', 'Heat pump', 'EV']" multiple chips closable-chips />
  </div>
</template>
