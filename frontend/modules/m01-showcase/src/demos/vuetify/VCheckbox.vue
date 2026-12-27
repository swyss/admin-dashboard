<script setup lang="ts">
import { ref } from 'vue'
const selected = ref(['email'])
</script>

<template>
  <v-checkbox v-model="selected" label="E-mail" value="email" hide-details />
  <v-checkbox v-model="selected" label="SMS" value="sms" color="primary" hide-details />
  <v-checkbox label="Indeterminate" indeterminate hide-details />
  <div class="d-flex align-center">Checkbox button only: <v-checkbox-btn color="secondary" /></div>
</template>
