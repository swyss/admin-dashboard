<template>
  <v-container class="border rounded">
    <v-row>
      <v-col v-for="n in 3" :key="n" cols="12" sm="4">
        <v-sheet class="pa-3 text-center" color="primary" rounded>col {{ n }}</v-sheet>
      </v-col>
    </v-row>
    <v-row align="center">
      <v-col cols="auto"><v-sheet class="pa-3" color="secondary" rounded>auto</v-sheet></v-col>
      <v-spacer />
      <v-col cols="auto"><v-sheet class="pa-3" color="secondary" rounded>spacer pushes right</v-sheet></v-col>
    </v-row>
  </v-container>
</template>
