<script setup lang="ts">
import { ref } from 'vue'
const text = ref('custom')
</script>

<template>
  <div style="max-width: 420px">
    <v-input prepend-icon="mdi-puzzle" :messages="['VInput wraps any control with messages and icons']">
      <v-field label="VField with native input" variant="outlined" :active="!!text">
        <input v-model="text" class="v-field__input" maxlength="20" />
      </v-field>
    </v-input>
    <div class="d-flex align-center ga-4 mt-4">
      <v-label text="VLabel" />
      <v-field-label floating>VFieldLabel</v-field-label>
      <v-counter :value="text.length" :max="20" active />
    </div>
    <v-messages :messages="['VMessages shows hints or errors']" active class="mt-2" />
  </div>
</template>
