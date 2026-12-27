<template>
  <v-layout class="border rounded overflow-hidden" style="height: 200px">
    <v-main class="pa-4">Main content with a custom layout item at the bottom.</v-main>
    <v-layout-item model-value position="bottom" size="56" class="d-flex align-center justify-center bg-secondary">
      Custom layout item
    </v-layout-item>
  </v-layout>
</template>
