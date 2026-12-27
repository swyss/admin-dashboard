<template>
  <div class="d-flex flex-wrap ga-4">
    <v-theme-provider theme="light" with-background class="pa-4 rounded border">
      <v-card title="Light theme" text="Forced light" width="220" />
    </v-theme-provider>
    <v-theme-provider theme="dark" with-background class="pa-4 rounded border">
      <v-card title="Dark theme" text="Forced dark" width="220" />
    </v-theme-provider>
  </div>
</template>
