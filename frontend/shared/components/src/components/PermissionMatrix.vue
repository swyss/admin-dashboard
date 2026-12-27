<script setup lang="ts">
import type { PermissionRow } from '../types'

withDefaults(
  defineProps<{
    permissions: readonly PermissionRow[]
    roles: readonly string[]
    roleLabels?: Record<string, string>
    permissionLabels?: Record<string, string>
    /** Highlights a role column (e.g. the current user's) */
    highlight?: string | null
    permissionHeader?: string
  }>(),
  { roleLabels: () => ({}), permissionLabels: () => ({}), highlight: null, permissionHeader: 'Permission' },
)
</script>

<template>
  <table class="perms">
    <thead>
      <tr>
        <th scope="col">{{ permissionHeader }}</th>
        <th v-for="r in roles" :key="r" scope="col" :class="{ 'perms__col--hl': r === highlight }">{{ roleLabels[r] ?? r }}</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="p in permissions" :key="p.key">
        <th scope="row">{{ permissionLabels[p.key] ?? p.key }}</th>
        <td v-for="r in roles" :key="r" :class="{ 'perms__col--hl': r === highlight }" :data-testid="`perm-${p.key}-${r}`">
          <span v-if="p.roles.includes(r)" class="mdi mdi-check perms__yes" aria-label="yes" />
          <span v-else class="perms__no" aria-label="no">–</span>
        </td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
.perms {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8125rem;
  color: rgb(var(--v-theme-on-surface, 0, 0, 0));
}
.perms th,
.perms td {
  padding: 5px 8px;
  border-bottom: 1px solid rgba(var(--v-border-color, 0, 0, 0), var(--v-border-opacity, 0.12));
}
.perms thead th {
  font-weight: 500;
  opacity: 0.75;
}
.perms tbody th {
  font-weight: 400;
  text-align: left;
}
.perms td,
.perms thead th:not(:first-child) {
  text-align: center;
}
.perms__col--hl {
  background: rgba(var(--v-theme-primary, 25, 118, 210), 0.07);
}
.perms__yes {
  font-size: 16px;
  color: rgb(var(--v-theme-success, 76, 175, 80));
}
.perms__no {
  opacity: 0.35;
}
</style>
