<script setup lang="ts">
import { ref } from 'vue'
const refreshed = ref(0)
function load({ done }: { done: () => void }) {
  setTimeout(() => {
    refreshed.value++
    done()
  }, 800)
}
</script>

<template>
  <v-card border flat max-width="360" height="200" class="overflow-hidden">
    <v-pull-to-refresh @load="load">
      <v-list>
        <v-list-item title="Pull down (touch / drag) to refresh" :subtitle="`Refreshed ${refreshed}×`" />
        <v-list-item v-for="n in 4" :key="n" :title="`Entry ${n}`" />
      </v-list>
    </v-pull-to-refresh>
  </v-card>
</template>
