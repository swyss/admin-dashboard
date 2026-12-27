<template>
  <v-hover v-slot="{ isHovering, props }">
    <v-card v-bind="props" :elevation="isHovering ? 12 : 2" :color="isHovering ? 'primary' : undefined" width="260" class="pa-6 text-center" style="transition: all 0.2s">
      {{ isHovering ? 'Hovering' : 'Hover me' }}
    </v-card>
  </v-hover>
</template>
