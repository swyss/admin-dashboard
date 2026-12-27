<script setup lang="ts">
import { ref } from 'vue'
const value = ref('')
</script>

<template>
  <v-validation v-slot="{ errorMessages, isValid }" v-model="value" :rules="[(v: string) => v.length >= 3 || 'Min. 3 characters']" validate-on="input">
    <div style="max-width: 360px">
      <input v-model="value" class="border rounded pa-2 w-100" placeholder="Custom input" />
      <div :class="isValid === false ? 'text-error' : 'text-success'" class="mt-1">
        {{ errorMessages.length ? errorMessages.join(', ') : 'valid' }}
      </div>
    </div>
  </v-validation>
</template>
