<template>
  <v-banner lines="two" icon="mdi-wifi-off" color="warning" border rounded>
    <v-banner-text>Connection to gateway lost. Values may be outdated.</v-banner-text>
    <v-banner-actions>
      <v-btn text="Dismiss" />
      <v-btn text="Retry" color="primary" />
    </v-banner-actions>
  </v-banner>
</template>
