<template>
  <div class="d-flex flex-column ga-6" style="max-width: 420px">
    <v-progress label="Upload" model-value="45" />
    <v-progress label="Storage" model-value="72" color="warning" value-format="[value] of [max] GB" max="100" />
    <v-progress label="Sync" type="circular" model-value="80" color="success" />
  </div>
</template>
