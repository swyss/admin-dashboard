<template>
  <div class="d-flex flex-column ga-3" style="max-width: 620px">
    <v-alert type="success" text="Backup completed." />
    <v-alert type="info" variant="tonal" closable>
      <v-alert-title>Maintenance window</v-alert-title>
      Saturday 02:00–04:00, services may be unavailable.
    </v-alert>
    <v-alert type="warning" variant="outlined" border="start" text="Disk usage above 80 %." />
    <v-alert type="error" prominent title="Communication lost" text="Gateway GW-07 not responding." />
  </div>
</template>
