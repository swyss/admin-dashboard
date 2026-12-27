<template>
  <v-autocomplete
    label="Device"
    :items="['Inverter 1', 'Inverter 2', 'Battery 1', 'Meter 1', 'Pump 1', 'Sensor 1']"
    prepend-inner-icon="mdi-magnify"
    clearable
    style="max-width: 420px"
  />
</template>
