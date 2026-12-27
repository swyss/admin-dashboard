<template>
  <div class="d-flex flex-column ga-4" style="max-width: 520px">
    <v-progress-linear model-value="64" color="primary" height="8" rounded />
    <v-progress-linear model-value="40" buffer-value="70" color="secondary" stream height="6" />
    <v-progress-linear indeterminate color="warning" />
    <v-progress-linear model-value="80" height="22" color="success" rounded>
      <template #default="{ value }"><strong>{{ Math.ceil(value) }} %</strong></template>
    </v-progress-linear>
  </div>
</template>
