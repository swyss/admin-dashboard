<script setup lang="ts">
const items = [
  {
    title: 'Plant Zürich',
    value: 'zh',
    children: [
      { title: 'Line 1', value: 'zh-1', children: [{ title: 'PLC 1', value: 'zh-1-plc' }, { title: 'Drive 1', value: 'zh-1-drv' }] },
      { title: 'Line 2', value: 'zh-2' },
    ],
  },
  { title: 'Plant Bern', value: 'be', children: [{ title: 'Line 1', value: 'be-1' }] },
]
</script>

<template>
  <v-treeview :items="items" item-value="value" open-all selectable select-strategy="classic" density="compact" indent-lines />
</template>
