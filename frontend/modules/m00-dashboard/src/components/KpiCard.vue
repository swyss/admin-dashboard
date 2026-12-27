<script setup lang="ts">
defineProps<{
  title: string
  value: string
  icon: string
  color?: string
  hint?: string
}>()
</script>

<template>
  <v-card class="h-100" border flat>
    <v-card-text class="d-flex align-center ga-4">
      <v-avatar :color="color ?? 'primary'" variant="tonal" rounded="lg" size="48">
        <v-icon :icon="icon" />
      </v-avatar>
      <div style="min-width: 0">
        <div class="text-label-large text-medium-emphasis text-truncate">{{ title }}</div>
        <div class="text-headline-small font-weight-bold kpi-value">{{ value }}</div>
        <div v-if="hint" class="text-body-small text-medium-emphasis">{{ hint }}</div>
      </div>
    </v-card-text>
  </v-card>
</template>

<style scoped>
.kpi-value {
  font-variant-numeric: tabular-nums;
}
</style>
