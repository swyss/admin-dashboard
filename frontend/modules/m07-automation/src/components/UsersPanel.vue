<script setup lang="ts">
import type { Role, UserAccount } from '@app/api'
import { formatTime, PermissionMatrix } from '@app/components'
import { errorMessage, useAuthStore } from '@app/core'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useAutomationStore } from '../store'

defineProps<{ intlLocale: string }>()
const { t, tm } = useI18n()
const store = useAutomationStore()
const auth = useAuthStore()
const ROLES: Role[] = ['admin', 'controller', 'viewer']
const roleLabels = computed(() => tm('automation.roles') as unknown as Record<string, string>)
const permissionLabels = computed(() => tm('automation.permissionNames') as unknown as Record<string, string>)
const roleItems = computed(() => ROLES.map((r) => ({ value: r, title: roleLabels.value[r] ?? r })))
const me = computed(() => auth.user?.username.toLowerCase() ?? '')

onMounted(() => {
  void store.loadPermissions()
  if (auth.isAdmin) void store.loadUsers()
})

type FormRef = { validate: () => Promise<{ valid: boolean }>; reset?: () => void } | null
const minLength = (v: string) => (v ?? '').length >= 12 || t('automation.users.minLength')
const usernameRule = (v: string) => /^[a-zA-Z0-9._-]{2,64}$/.test(v ?? '') || t('automation.users.pattern')
const required = (v: unknown) => (v !== null && v !== undefined && String(v).trim() !== '') || t('automation.fields.required')

// -- Create -------------------------------------------------------------------
const createOpen = ref(false)
const createRef = ref<FormRef>(null)
const createForm = ref({ username: '', displayName: '', role: 'viewer' as Role, password: '' })
async function create(): Promise<void> {
  if (!createRef.value || !(await createRef.value.validate()).valid) return
  if (await store.createUser({ ...createForm.value, active: true })) {
    createOpen.value = false
    createForm.value = { username: '', displayName: '', role: 'viewer', password: '' }
  }
}

// -- Password reset / delete ---------------------------------------------------
const resetFor = ref<UserAccount | null>(null)
const resetRef = ref<FormRef>(null)
const resetPassword = ref('')
async function reset(): Promise<void> {
  if (!resetFor.value || !resetRef.value || !(await resetRef.value.validate()).valid) return
  if (await store.updateUser(resetFor.value.username, { password: resetPassword.value })) {
    resetFor.value = null
    resetPassword.value = ''
  }
}
const deleteFor = ref<UserAccount | null>(null)
async function remove(): Promise<void> {
  if (deleteFor.value && (await store.deleteUser(deleteFor.value.username))) deleteFor.value = null
}

// -- Own password ----------------------------------------------------------------
const ownRef = ref<FormRef>(null)
const own = ref({ currentPassword: '', newPassword: '' })
const ownState = ref<'idle' | 'saving' | 'done' | 'error'>('idle')
const ownError = ref('')
async function changeOwn(): Promise<void> {
  if (!ownRef.value || !(await ownRef.value.validate()).valid) return
  ownState.value = 'saving'
  try {
    await auth.changePassword(own.value)
    own.value = { currentPassword: '', newPassword: '' }
    ownState.value = 'done'
  } catch (err) {
    ownError.value = errorMessage(err)
    ownState.value = 'error'
  }
}
const headers = computed(() => [
  { title: t('automation.users.username'), key: 'username' },
  { title: t('automation.users.displayName'), key: 'displayName' },
  { title: t('automation.users.role'), key: 'role', minWidth: 170 },
  { title: t('automation.users.active'), key: 'active', width: 90 },
  { title: t('automation.users.lastLogin'), key: 'lastLoginAt' },
  { title: '', key: 'actions', sortable: false, align: 'end' as const },
])
</script>

<template>
  <v-row density="compact">
    <v-col cols="12" lg="7">
      <v-card border flat class="h-100" data-testid="users-card">
        <v-card-title class="d-flex align-center">
          {{ t('automation.users.title') }}
          <v-spacer />
          <v-btn v-if="auth.isAdmin" size="small" variant="tonal" prepend-icon="mdi-account-plus" data-testid="user-add" @click="createOpen = true">
            {{ t('automation.users.add') }}
          </v-btn>
        </v-card-title>
        <v-card-subtitle v-if="auth.isAdmin">{{ t('automation.users.sessionsNote') }}</v-card-subtitle>
        <v-card-text>
          <p v-if="!auth.isAdmin" class="text-body-medium text-medium-emphasis">{{ t('automation.users.adminOnly') }}</p>
          <v-data-table v-else :headers="headers" :items="store.users" item-value="username" density="compact" :items-per-page="-1" hide-default-footer>
            <template #[`item.username`]="{ item }">
              <span class="font-weight-medium">{{ item.username }}</span>
              <v-chip v-if="item.username.toLowerCase() === me" size="x-small" class="ml-1">{{ t('automation.users.you') }}</v-chip>
            </template>
            <template #[`item.role`]="{ item }">
              <v-select
                :model-value="item.role"
                :items="roleItems"
                density="compact"
                variant="plain"
                hide-details
                style="min-width: 150px"
                :disabled="store.isBusy(`user:${item.username}`)"
                :data-testid="`user-role-${item.username}`"
                @update:model-value="(role: Role) => store.updateUser(item.username, { role })"
              />
            </template>
            <template #[`item.active`]="{ item }">
              <v-switch
                :model-value="item.active"
                color="primary"
                density="compact"
                hide-details
                inset
                :disabled="item.username.toLowerCase() === me"
                @update:model-value="(active: boolean | null) => store.updateUser(item.username, { active: Boolean(active) })"
              />
            </template>
            <template #[`item.lastLoginAt`]="{ item }">
              {{ item.lastLoginAt ? formatTime(item.lastLoginAt, 'datetime', intlLocale) : t('automation.users.never') }}
            </template>
            <template #[`item.actions`]="{ item }">
              <span class="text-no-wrap">
              <v-btn icon="mdi-lock-reset" size="small" variant="text" :aria-label="t('automation.users.resetPassword')" @click="resetFor = item" />
              <v-btn
                icon="mdi-delete"
                size="small"
                variant="text"
                color="error"
                :disabled="item.username.toLowerCase() === me"
                :aria-label="t('automation.delete')"
                @click="deleteFor = item"
              />
              </span>
            </template>
          </v-data-table>
        </v-card-text>
      </v-card>
    </v-col>
    <v-col cols="12" lg="5">
      <v-card border flat class="mb-3" data-testid="permissions-card">
        <v-card-title>{{ t('automation.users.permissions') }}</v-card-title>
        <v-card-text>
          <PermissionMatrix
            :permissions="store.permissions"
            :roles="ROLES"
            :role-labels="roleLabels"
            :permission-labels="permissionLabels"
            :highlight="auth.user?.role ?? null"
            :permission-header="t('automation.users.permission')"
          />
        </v-card-text>
      </v-card>
      <v-card border flat>
        <v-card-title>{{ t('automation.users.myAccount') }}</v-card-title>
        <v-card-text>
          <v-form ref="ownRef" class="d-flex flex-column ga-3" @submit.prevent="changeOwn">
            <v-text-field v-model="own.currentPassword" type="password" autocomplete="current-password" :label="t('automation.users.currentPassword')" :rules="[required]" />
            <v-text-field v-model="own.newPassword" type="password" autocomplete="new-password" :label="t('automation.users.newPassword')" :rules="[minLength]" :hint="t('automation.users.passwordHint')" />
            <v-alert v-if="ownState === 'done'" type="success" variant="tonal" density="compact" :text="t('automation.users.passwordChanged')" />
            <v-alert v-if="ownState === 'error'" type="error" variant="tonal" density="compact" :text="ownError" />
            <div><v-btn type="submit" variant="tonal" :loading="ownState === 'saving'">{{ t('automation.users.changePassword') }}</v-btn></div>
          </v-form>
        </v-card-text>
      </v-card>
    </v-col>

    <v-dialog v-model="createOpen" max-width="480">
      <v-card :title="t('automation.users.add')">
        <v-form ref="createRef" @submit.prevent="create">
          <v-card-text class="d-flex flex-column ga-3">
            <v-text-field v-model="createForm.username" :label="t('automation.users.username')" maxlength="64" autocomplete="off" :rules="[usernameRule]" data-testid="user-username" />
            <v-text-field v-model="createForm.displayName" :label="t('automation.users.displayName')" maxlength="80" :rules="[required]" data-testid="user-display" />
            <v-select v-model="createForm.role" :items="roleItems" :label="t('automation.users.role')" data-testid="user-role" />
            <v-text-field
              v-model="createForm.password"
              type="password"
              autocomplete="new-password"
              :label="t('automation.users.password')"
              :rules="[minLength]"
              :hint="t('automation.users.passwordHint')"
              data-testid="user-password"
            />
          </v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="createOpen = false">{{ t('automation.cancel') }}</v-btn>
            <v-btn type="submit" color="primary" :loading="store.isBusy('user-save')" data-testid="user-save">{{ t('automation.save') }}</v-btn>
          </v-card-actions>
        </v-form>
      </v-card>
    </v-dialog>

    <v-dialog :model-value="resetFor !== null" max-width="420" @update:model-value="(open: boolean) => !open && (resetFor = null)">
      <v-card :title="`${t('automation.users.resetPassword')}: ${resetFor?.username ?? ''}`">
        <v-form ref="resetRef" @submit.prevent="reset">
          <v-card-text>
            <v-text-field v-model="resetPassword" type="password" autocomplete="new-password" :label="t('automation.users.newPassword')" :rules="[minLength]" :hint="t('automation.users.passwordHint')" persistent-hint />
          </v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="resetFor = null">{{ t('automation.cancel') }}</v-btn>
            <v-btn type="submit" color="primary">{{ t('automation.save') }}</v-btn>
          </v-card-actions>
        </v-form>
      </v-card>
    </v-dialog>

    <v-dialog :model-value="deleteFor !== null" max-width="420" @update:model-value="(open: boolean) => !open && (deleteFor = null)">
      <v-card :title="t('automation.delete')" :text="t('automation.users.deleteConfirm', { name: deleteFor?.username ?? '' })">
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="deleteFor = null">{{ t('automation.cancel') }}</v-btn>
          <v-btn color="error" variant="flat" @click="remove">{{ t('automation.delete') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-row>
</template>
