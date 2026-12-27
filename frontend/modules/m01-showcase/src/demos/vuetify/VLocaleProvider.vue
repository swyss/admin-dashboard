<script setup lang="ts">
import { ref } from 'vue'
const page = ref(1)
</script>

<template>
  <v-locale-provider rtl>
    <v-card title="Right-to-left" border flat max-width="420">
      <v-card-text>
        <v-pagination v-model="page" :length="5" density="compact" />
      </v-card-text>
    </v-card>
  </v-locale-provider>
</template>
