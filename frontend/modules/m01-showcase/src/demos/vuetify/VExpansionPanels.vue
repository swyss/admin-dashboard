<template>
  <v-expansion-panels variant="accordion" style="max-width: 520px">
    <v-expansion-panel v-for="i in 3" :key="i">
      <v-expansion-panel-title>Section {{ i }}</v-expansion-panel-title>
      <v-expansion-panel-text>Content of section {{ i }}. Panels can be accordion, inset or popout.</v-expansion-panel-text>
    </v-expansion-panel>
  </v-expansion-panels>
</template>
