<script setup lang="ts">
import { ref } from 'vue'
const selected = ref(['inbox'])
const avatar = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"%3E%3Crect width="40" height="40" fill="%23009688"/%3E%3C/svg%3E'
</script>

<template>
  <v-card max-width="420" border flat>
    <v-list v-model:selected="selected" nav>
      <v-list-subheader>Mailbox</v-list-subheader>
      <v-list-item value="inbox" prepend-icon="mdi-inbox" title="Inbox" />
      <v-list-item value="sent" prepend-icon="mdi-send" title="Sent" />
      <v-list-group value="folders">
        <template #activator="{ props }">
          <v-list-item v-bind="props" prepend-icon="mdi-folder" title="Folders" />
        </template>
        <v-list-item value="work" title="Work" />
        <v-list-item value="private" title="Private" />
      </v-list-group>
      <v-divider class="my-2" />
      <v-list-item>
        <template #prepend>
          <v-list-item-media><v-list-img :src="avatar" style="width: 40px; height: 40px; border-radius: 50%" /></v-list-item-media>
        </template>
        <v-list-item-title>Custom media</v-list-item-title>
        <v-list-item-subtitle>with list-item-action</v-list-item-subtitle>
        <template #append>
          <v-list-item-action><v-checkbox-btn /></v-list-item-action>
        </template>
      </v-list-item>
    </v-list>
  </v-card>
</template>
