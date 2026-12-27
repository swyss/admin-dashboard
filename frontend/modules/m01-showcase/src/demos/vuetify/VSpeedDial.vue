<template>
  <v-speed-dial location="right center" transition="slide-x-transition">
    <template #activator="{ props }">
      <v-fab v-bind="props" icon="mdi-plus" color="primary" />
    </template>
    <v-btn key="1" icon="mdi-pencil" />
    <v-btn key="2" icon="mdi-content-copy" />
    <v-btn key="3" icon="mdi-delete" color="error" />
  </v-speed-dial>
</template>
