<template>
  <div class="d-flex flex-column ga-3">
    <div class="d-flex ga-2"><v-btn>Default</v-btn><v-btn>Buttons</v-btn></div>
    <v-defaults-provider :defaults="{ VBtn: { color: 'secondary', variant: 'tonal', rounded: 'xl' } }">
      <div class="d-flex ga-2"><v-btn>Scoped</v-btn><v-btn>Defaults</v-btn></div>
    </v-defaults-provider>
  </div>
</template>
