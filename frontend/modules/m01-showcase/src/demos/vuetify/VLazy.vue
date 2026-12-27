<template>
  <v-sheet height="200" class="overflow-y-auto border rounded" style="max-width: 420px">
    <div style="height: 300px" class="pa-4">Scroll down — the card below is rendered only when visible.</div>
    <v-lazy :min-height="120" :options="{ threshold: 0.5 }" transition="fade-transition">
      <v-card color="secondary" class="ma-4" title="Lazily rendered" text="Mounted on intersection." />
    </v-lazy>
  </v-sheet>
</template>
