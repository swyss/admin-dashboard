<script setup lang="ts">
import { ref } from 'vue'
const valid = ref(false)
const email = ref('')
const rules = {
  required: (v: string) => !!v || 'Required',
  email: (v: string) => /.+@.+\..+/.test(v) || 'Invalid e-mail',
}
</script>

<template>
  <v-form v-model="valid" style="max-width: 420px" @submit.prevent>
    <v-text-field v-model="email" label="E-mail" :rules="[rules.required, rules.email]" />
    <v-btn type="submit" color="primary" :disabled="!valid">Submit</v-btn>
    <span class="ms-3">valid: {{ valid }}</span>
  </v-form>
</template>
