<script setup lang="ts">
import { ref } from 'vue'
const code = ref('')
const grouped = ref('')
</script>

<template>
  <v-otp-input v-model="code" length="6" style="max-width: 400px" />
  <div class="mb-4">Code: {{ code }}</div>
  <v-otp-input v-model="grouped" length="6" style="max-width: 420px">
    <template #fields>
      <v-otp-group>
        <v-otp-field v-for="i in 3" :key="i" :index="i - 1" />
      </v-otp-group>
      <v-otp-separator>–</v-otp-separator>
      <v-otp-group>
        <v-otp-field v-for="i in 3" :key="i" :index="i + 2" />
      </v-otp-group>
    </template>
  </v-otp-input>
</template>
