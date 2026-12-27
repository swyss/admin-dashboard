<script setup lang="ts">
import { demoImage } from '../demo-assets'
</script>

<template>
  <v-card max-width="380" border>
    <v-img :src="demoImage(3)" height="160" cover />
    <v-card-item>
      <v-card-title>Substation Nord</v-card-title>
      <v-card-subtitle>Commissioned 2024</v-card-subtitle>
      <template #append>
        <v-chip color="success" size="small">online</v-chip>
      </template>
    </v-card-item>
    <v-card-text>Transformer load 64 %, all feeders in normal operation.</v-card-text>
    <v-card-actions>
      <v-btn text="Details" color="primary" />
      <v-spacer />
      <v-btn icon="mdi-share-variant" />
    </v-card-actions>
  </v-card>
</template>
