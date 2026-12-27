<script setup lang="ts">
import type { Plant, PlantCreate } from '@app/api'
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps<{ plant: Plant | null }>()
const open = defineModel<boolean>({ required: true })
const emit = defineEmits<{
  save: [data: PlantCreate, id: number | undefined, done: (error?: string) => void]
  delete: [plant: Plant]
}>()

const { t } = useI18n()
const ENTITY = /^(plant|sensor)\.[a-z0-9_]{1,100}$/

const empty = (): PlantCreate => ({
  name: '',
  species: '',
  location: '',
  wateringIntervalDays: 7,
  fertilizeIntervalDays: 30,
  moistureMin: 20,
  moistureMax: 60,
  light: 'medium',
  notes: '',
  sensorEntityId: null,
  lastWatered: null,
})

const form = ref<PlantCreate>(empty())
const moistureRange = ref<[number, number]>([20, 60])
const valid = ref(false)
const saving = ref(false)
const error = ref<string | null>(null)
const confirmDelete = ref(false)

watch(open, (isOpen) => {
  if (!isOpen) return
  error.value = null
  confirmDelete.value = false
  const p = props.plant
  form.value = p
    ? {
        name: p.name,
        species: p.species,
        location: p.location,
        wateringIntervalDays: p.wateringIntervalDays,
        fertilizeIntervalDays: p.fertilizeIntervalDays,
        moistureMin: p.moistureMin,
        moistureMax: p.moistureMax,
        light: p.light,
        notes: p.notes,
        sensorEntityId: p.sensorEntityId,
      }
    : empty()
  moistureRange.value = [form.value.moistureMin ?? 20, form.value.moistureMax ?? 60]
})

const rules = {
  required: (v: string) => !!v?.trim() || t('home.plants.form.required'),
  entity: (v: string | null) => !v || ENTITY.test(v) || t('home.plants.form.invalidEntity'),
  interval: (v: number) => (Number.isInteger(Number(v)) && Number(v) >= 1) || t('home.plants.form.required'),
}

const lights = computed(() =>
  (['low', 'medium', 'bright', 'direct'] as const).map((value) => ({ value, title: t(`home.plants.form.lights.${value}`) })),
)

function submit(): void {
  if (!valid.value || saving.value) return
  const [min, max] = moistureRange.value
  const data: PlantCreate = {
    ...form.value,
    name: form.value.name.trim(),
    wateringIntervalDays: Number(form.value.wateringIntervalDays),
    fertilizeIntervalDays: Number(form.value.fertilizeIntervalDays),
    moistureMin: Math.round(min),
    moistureMax: Math.round(Math.max(max, min + 1)),
    sensorEntityId: form.value.sensorEntityId?.trim() || null,
  }
  // lastWatered is only accepted when creating a plant
  if (props.plant) delete data.lastWatered
  saving.value = true
  emit('save', data, props.plant?.id, (message) => {
    saving.value = false
    if (message) error.value = message
    else open.value = false
  })
}

function remove(): void {
  if (!props.plant) return
  if (!confirmDelete.value) {
    confirmDelete.value = true
    return
  }
  emit('delete', props.plant)
  open.value = false
}

</script>

<template>
  <v-dialog v-model="open" max-width="560" scrollable>
    <v-card :title="plant ? t('home.plants.edit') : t('home.plants.add')">
      <v-card-text>
        <v-form v-model="valid" data-testid="plant-form" @submit.prevent="submit">
          <v-row density="compact">
            <v-col cols="12" sm="6">
              <v-text-field v-model="form.name" :label="t('home.plants.form.name')" :rules="[rules.required]" maxlength="80" autofocus data-testid="plant-name" />
            </v-col>
            <v-col cols="12" sm="6">
              <v-text-field v-model="form.species" :label="t('home.plants.form.species')" maxlength="120" />
            </v-col>
            <v-col cols="12" sm="6">
              <v-text-field v-model="form.location" :label="t('home.plants.form.location')" maxlength="80" />
            </v-col>
            <v-col cols="12" sm="6">
              <v-select v-model="form.light" :items="lights" :label="t('home.plants.form.light')" />
            </v-col>
            <v-col cols="6">
              <v-number-input v-model="form.wateringIntervalDays" :label="t('home.plants.form.wateringInterval')" :min="1" :max="90" control-variant="stacked" :rules="[rules.interval]" />
            </v-col>
            <v-col cols="6">
              <v-number-input v-model="form.fertilizeIntervalDays" :label="t('home.plants.form.fertilizeInterval')" :min="1" :max="365" control-variant="stacked" :rules="[rules.interval]" />
            </v-col>
            <v-col cols="12">
              <div class="text-body-small text-medium-emphasis mb-6">{{ t('home.plants.form.moisture') }}</div>
              <v-range-slider v-model="moistureRange" :min="0" :max="100" :step="1" thumb-label="always" color="success" hide-details />
            </v-col>
            <v-col cols="12" sm="6">
              <v-text-field
                v-model="form.sensorEntityId"
                :label="t('home.plants.form.sensor')"
                :hint="t('home.plants.form.sensorHint')"
                :rules="[rules.entity]"
                maxlength="110"
                persistent-hint
              />
            </v-col>
            <v-col v-if="!plant" cols="12" sm="6">
              <v-text-field v-model="form.lastWatered" type="date" :label="t('home.plants.form.lastWatered')" />
            </v-col>
            <v-col cols="12">
              <v-textarea v-model="form.notes" :label="t('home.plants.form.notes')" rows="2" auto-grow maxlength="2000" />
            </v-col>
          </v-row>
          <v-alert v-if="error" type="error" variant="tonal" density="compact" :text="error" />
        </v-form>
      </v-card-text>
      <v-card-actions>
        <v-btn v-if="plant" :color="confirmDelete ? 'error' : undefined" :variant="confirmDelete ? 'flat' : 'text'" prepend-icon="mdi-delete" @click="remove">
          {{ confirmDelete ? t('home.plants.deleteConfirm', { name: plant.name }) : t('home.plants.delete') }}
        </v-btn>
        <v-spacer />
        <v-btn @click="open = false">{{ t('home.plants.cancel') }}</v-btn>
        <v-btn color="primary" variant="flat" :loading="saving" :disabled="!valid" data-testid="plant-save" @click="submit">
          {{ t('home.plants.save') }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
