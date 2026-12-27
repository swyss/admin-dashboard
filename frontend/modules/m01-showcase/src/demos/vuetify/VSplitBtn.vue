<template>
  <v-split-btn text="Deploy" color="primary" prepend-icon="mdi-rocket-launch">
    <template #menu>
      <v-list density="compact">
        <v-list-item title="Deploy to staging" />
        <v-list-item title="Deploy to production" />
      </v-list>
    </template>
  </v-split-btn>
</template>
