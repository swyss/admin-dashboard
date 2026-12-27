<script setup lang="ts">
const team = ['AB', 'CD', 'EF', 'GH', 'IJ', 'KL'].map((text, i) => ({
  text,
  color: ['primary', 'secondary', 'success', 'warning', 'info', 'error'][i],
}))
</script>

<template>
  <v-avatar-group :items="team" item-props :limit="4" />
</template>
