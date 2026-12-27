<template>
  <v-footer class="justify-center ga-2 flex-column" color="surface-variant" rounded>
    <div class="d-flex ga-2">
      <v-btn v-for="icon in ['mdi-github', 'mdi-linkedin', 'mdi-email']" :key="icon" :icon="icon" variant="text" density="comfortable" />
    </div>
    <div>{{ new Date().getFullYear() }} — Modular Admin</div>
  </v-footer>
</template>
