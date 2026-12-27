<template>
  <v-infinite-carousel height="90" gap="16" speed="40" pause-on-hover>
    <v-chip v-for="n in 10" :key="n" size="large" variant="tonal" color="primary">Partner {{ n }}</v-chip>
  </v-infinite-carousel>
</template>
