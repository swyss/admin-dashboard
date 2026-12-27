<template>
  <v-layout class="border rounded overflow-hidden" style="height: 180px">
    <v-app-bar color="primary" density="comfortable">
      <v-app-bar-nav-icon />
      <v-app-bar-title>Application</v-app-bar-title>
      <template #append>
        <v-btn icon="mdi-magnify" />
        <v-btn icon="mdi-dots-vertical" />
      </template>
    </v-app-bar>
    <v-main class="d-flex align-center justify-center">Content</v-main>
  </v-layout>
</template>
