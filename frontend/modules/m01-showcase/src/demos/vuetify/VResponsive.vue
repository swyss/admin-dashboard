<template>
  <div class="d-flex ga-4" style="max-width: 520px">
    <v-responsive :aspect-ratio="16 / 9" class="border rounded bg-surface-variant">
      <div class="pa-3">16:9</div>
    </v-responsive>
    <v-responsive :aspect-ratio="1" class="border rounded bg-surface-variant">
      <div class="pa-3">1:1</div>
    </v-responsive>
  </div>
</template>
