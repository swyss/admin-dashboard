<script setup lang="ts">
import { demoImage } from '../demo-assets'
</script>

<template>
  <div class="d-flex ga-3 align-center">
    <v-avatar color="primary">AB</v-avatar>
    <v-avatar color="secondary" icon="mdi-account" />
    <v-avatar :image="demoImage(2, 100, 100)" size="56" />
    <v-avatar color="warning" rounded="lg" size="48"><v-icon icon="mdi-robot-industrial" /></v-avatar>
  </div>
</template>
