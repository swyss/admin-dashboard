<script setup lang="ts">
import { defineComponent, h, ref, shallowRef } from 'vue'

// Two small inline components with local state
const Counter = defineComponent({
  name: 'DemoCounter',
  setup() {
    const count = ref(0)
    return () => h('button', { class: 'v-btn v-btn--variant-tonal pa-2', onClick: () => count.value++ }, `Counter: ${count.value}`)
  },
})
const Notes = defineComponent({
  name: 'DemoNotes',
  setup() {
    const text = ref('')
    return () => h('input', { class: 'border rounded pa-2', placeholder: 'Type…', value: text.value, onInput: (e: Event) => (text.value = (e.target as HTMLInputElement).value) })
  },
})
const current = shallowRef(Counter)
const keep = ref(true)
</script>

<template>
  <div class="d-flex ga-2 align-center mb-4">
    <v-btn-toggle :model-value="current === Counter ? 0 : 1" mandatory variant="outlined" divided>
      <v-btn @click="current = Counter">Counter</v-btn>
      <v-btn @click="current = Notes">Notes</v-btn>
    </v-btn-toggle>
    <v-switch v-model="keep" label="KeepAlive" hide-details color="primary" class="ms-4" />
  </div>
  <KeepAlive v-if="keep"><component :is="current" /></KeepAlive>
  <component :is="current" v-else />
</template>
