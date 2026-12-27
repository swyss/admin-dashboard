<template>
  <div class="d-flex flex-wrap ga-4">
    <v-sheet v-for="e in [0, 4, 12]" :key="e" :elevation="e" width="140" height="90" rounded="lg" class="d-flex align-center justify-center">
      elevation {{ e }}
    </v-sheet>
    <v-sheet color="primary" border width="140" height="90" rounded="xl" class="d-flex align-center justify-center">colored</v-sheet>
  </div>
</template>
