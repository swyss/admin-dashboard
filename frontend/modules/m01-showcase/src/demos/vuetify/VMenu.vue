<template>
  <v-menu>
    <template #activator="{ props }">
      <v-btn v-bind="props" append-icon="mdi-chevron-down" color="primary">Actions</v-btn>
    </template>
    <v-list density="compact">
      <v-list-item prepend-icon="mdi-play" title="Start" />
      <v-list-item prepend-icon="mdi-stop" title="Stop" />
      <v-list-item prepend-icon="mdi-restart" title="Restart" />
    </v-list>
  </v-menu>
</template>
