<script setup lang="ts">
import type { Alarm, AlarmSeverity } from '@app/api'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{
  alarms: Alarm[]
  canAcknowledge: boolean
  pending: Set<string>
}>()
const emit = defineEmits<{ acknowledge: [id: string] }>()

const { t, d } = useI18n()
const showAcknowledged = ref(false)

const SEVERITY: Record<AlarmSeverity, { color: string; icon: string }> = {
  critical: { color: 'error', icon: 'mdi-alert-octagon' },
  warning: { color: 'warning', icon: 'mdi-alert' },
  info: { color: 'info', icon: 'mdi-information' },
}

const visible = computed(() => props.alarms.filter((a) => showAcknowledged.value || !a.acknowledged).slice(0, 50))
</script>

<template>
  <v-card class="h-100" border flat>
    <v-card-item>
      <v-card-title>{{ t('dashboard.alarms.title') }}</v-card-title>
      <template #append>
        <v-switch
          v-model="showAcknowledged"
          :label="t('dashboard.alarms.showAcknowledged')"
          density="compact"
          color="primary"
          hide-details
        />
      </template>
    </v-card-item>
    <v-list lines="two" density="compact" max-height="360" class="overflow-y-auto" data-testid="alarm-list">
      <v-list-item v-for="a in visible" :key="a.id" :class="{ 'text-disabled': a.acknowledged }">
        <template #prepend>
          <v-icon :icon="SEVERITY[a.severity].icon" :color="a.acknowledged ? undefined : SEVERITY[a.severity].color" />
        </template>
        <v-list-item-title>{{ a.message }}</v-list-item-title>
        <v-list-item-subtitle>
          {{ a.deviceId }} · {{ d(new Date(a.raisedAt), 'short') }}
          <template v-if="a.acknowledgedBy"> · {{ t('dashboard.alarms.acknowledgedBy', { user: a.acknowledgedBy }) }}</template>
        </v-list-item-subtitle>
        <template #append>
          <v-tooltip v-if="!a.acknowledged" :text="canAcknowledge ? t('dashboard.alarms.acknowledge') : t('dashboard.alarms.onlyAdmin')">
            <template #activator="{ props: tip }">
              <span v-bind="tip">
                <v-btn
                  icon="mdi-check"
                  size="small"
                  variant="tonal"
                  :disabled="!canAcknowledge"
                  :loading="pending.has(a.id)"
                  :aria-label="t('dashboard.alarms.acknowledge')"
                  :data-testid="`ack-${a.id}`"
                  @click="emit('acknowledge', a.id)"
                />
              </span>
            </template>
          </v-tooltip>
        </template>
      </v-list-item>
      <v-list-item v-if="visible.length === 0" :title="t('dashboard.alarms.none')" prepend-icon="mdi-check-circle" />
    </v-list>
  </v-card>
</template>
