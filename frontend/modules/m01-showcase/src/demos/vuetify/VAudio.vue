<script setup lang="ts">
// CC0 sample from MDN (requires internet access)
const src = 'https://interactive-examples.mdn.mozilla.net/media/cc0-audio/t-rex-roar.mp3'
</script>

<template>
  <v-audio :src="src" max-width="520" />
</template>
