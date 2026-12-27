<script setup lang="ts">
const items = [
  { title: 'Plants', disabled: false, href: '#' },
  { title: 'Zürich', disabled: false, href: '#' },
  { title: 'Line 3', disabled: true },
]
</script>

<template>
  <v-breadcrumbs :items="items">
    <template #divider><v-breadcrumbs-divider>›</v-breadcrumbs-divider></template>
  </v-breadcrumbs>
  <v-breadcrumbs>
    <v-breadcrumbs-item title="Home" href="#" />
    <v-breadcrumbs-divider />
    <v-breadcrumbs-item title="Current" disabled />
  </v-breadcrumbs>
</template>
