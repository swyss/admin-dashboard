<template>
  <div class="d-flex ga-4">
    <v-tooltip text="Tooltip on top" location="top">
      <template #activator="{ props }"><v-btn v-bind="props">Top</v-btn></template>
    </v-tooltip>
    <v-tooltip text="Tooltip at the end" location="end">
      <template #activator="{ props }"><v-btn v-bind="props" icon="mdi-information" variant="text" /></template>
    </v-tooltip>
  </div>
</template>
