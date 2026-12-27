<script setup lang="ts">
import type { DateInput, ExpenseInput, RelationshipProfile } from '@app/api'
import { BucketList, DateCountdownList, ExpenseSplit, MoodTracker, NoteBoard, TogetherCounter } from '@app/components'
import { useAuthStore } from '@app/core'
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import messages from '../locales'
import { useRelationshipStore } from '../store'

const { t, tm, locale } = useI18n()
const store = useRelationshipStore()
const auth = useAuthStore()
const editable = computed(() => auth.canOperate)
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const L = computed(() => tm('relationship.labels') as unknown as (typeof messages.de)['labels'])
const kinds = computed(() => tm('relationship.kinds') as unknown as Record<string, string>)
const categories = computed(() => tm('relationship.categories') as unknown as Record<string, string>)
const profile = computed(() => store.data?.profile ?? null)
const currency = computed(() => profile.value?.currency ?? 'CHF')
const today = () => new Date().toLocaleDateString('sv-SE') // YYYY-MM-DD in local time
const required = (v: unknown) => (v !== null && v !== undefined && String(v).trim() !== '') || t('relationship.form.required')

onMounted(() => void store.load())

// -----------------------------------------------------------------------------
// Dialogs
// -----------------------------------------------------------------------------
type FormRef = { validate: () => Promise<{ valid: boolean }> } | null
const profileFormRef = ref<FormRef>(null)
const dateFormRef = ref<FormRef>(null)
const expenseFormRef = ref<FormRef>(null)
const isValid = async (form: FormRef) => (form ? (await form.validate()).valid : false)

const profileDialog = ref(false)
const profileForm = ref<RelationshipProfile>({ partnerA: '', partnerB: '', togetherSince: today(), currency: 'CHF' })
function openProfile(): void {
  profileForm.value = profile.value ? { ...profile.value } : { partnerA: '', partnerB: '', togetherSince: today(), currency: 'CHF' }
  profileDialog.value = true
}
async function saveProfile(): Promise<void> {
  if ((await isValid(profileFormRef.value)) && (await store.saveProfile(profileForm.value))) profileDialog.value = false
}

const dateDialog = ref(false)
const dateForm = ref<DateInput>({ title: '', date: today(), kind: 'event', yearly: true, notes: '' })
async function saveDate(): Promise<void> {
  if ((await isValid(dateFormRef.value)) && (await store.addDate(dateForm.value))) {
    dateDialog.value = false
    dateForm.value = { title: '', date: today(), kind: 'event', yearly: true, notes: '' }
  }
}

const expenseDialog = ref(false)
const expenseForm = ref<ExpenseInput>({ title: '', amount: 0, paidBy: 'a', shareA: 50, date: today(), category: 'groceries' })
async function saveExpense(): Promise<void> {
  if ((await isValid(expenseFormRef.value)) && (await store.addExpense({ ...expenseForm.value, amount: Number(expenseForm.value.amount) }))) {
    expenseDialog.value = false
    expenseForm.value = { title: '', amount: 0, paidBy: 'a', shareA: 50, date: today(), category: 'groceries' }
  }
}
const kindItems = computed(() => Object.entries(kinds.value).map(([value, title]) => ({ value, title })))
const categoryItems = computed(() => Object.entries(categories.value).map(([value, title]) => ({ value, title })))
const partnerItems = computed(() => [
  { value: 'a', title: profile.value?.partnerA ?? 'A' },
  { value: 'b', title: profile.value?.partnerB ?? 'B' },
])
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('relationship.title') }}</h1>
      <v-chip v-if="!editable" size="small" variant="outlined" prepend-icon="mdi-eye">{{ t('relationship.readonlyHint') }}</v-chip>
      <v-spacer />
      <v-btn v-if="editable && profile" variant="text" prepend-icon="mdi-account-heart" @click="openProfile">{{ t('relationship.editProfile') }}</v-btn>
      <v-btn prepend-icon="mdi-refresh" variant="text" :loading="store.loading" @click="store.load()">{{ t('relationship.reload') }}</v-btn>
    </div>
    <v-alert v-if="store.error" type="warning" variant="tonal" class="mb-4" closable :title="t('relationship.error')" :text="store.error" @click:close="store.error = null" />

    <v-card v-if="store.data && !profile" border flat class="mb-4" data-testid="relationship-setup">
      <v-card-title>{{ t('relationship.setupTitle') }}</v-card-title>
      <v-card-text>{{ t('relationship.setupHint') }}</v-card-text>
      <v-card-actions><v-btn v-if="editable" color="primary" @click="openProfile">{{ t('relationship.editProfile') }}</v-btn></v-card-actions>
    </v-card>

    <v-row v-if="store.data && profile" density="compact">
      <v-col cols="12" md="5">
        <v-card border flat class="h-100" data-testid="relationship-together">
          <v-card-title>{{ t('relationship.together') }}</v-card-title>
          <v-card-text>
            <TogetherCounter
              :partner-a="profile.partnerA"
              :partner-b="profile.partnerB"
              :since="profile.togetherSince"
              :locale="intlLocale"
              :labels="{ together: L.together, days: L.days, years: L.years, months: L.months, anniversary: L.anniversary, inDays: L.inDays, milestone: L.milestone }"
            />
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" md="7">
        <v-card border flat class="h-100">
          <v-card-title class="d-flex align-center">
            {{ t('relationship.dates') }}
            <v-spacer />
            <v-btn v-if="editable" size="small" variant="text" prepend-icon="mdi-plus" data-testid="date-add" @click="dateDialog = true">
              {{ t('relationship.addDate') }}
            </v-btn>
          </v-card-title>
          <v-card-text>
            <DateCountdownList
              :items="store.data.dates"
              :limit="6"
              :removable="editable"
              :locale="intlLocale"
              :labels="{ ...kinds, today: L.today, tomorrow: L.tomorrow, inDays: L.inDays, ago: L.ago, empty: L.noDates, remove: L.remove, years: L.yearsOrdinal }"
              @remove="store.removeDate"
            />
          </v-card-text>
        </v-card>
      </v-col>

      <v-col cols="12" md="5">
        <v-card border flat class="h-100" data-testid="relationship-mood">
          <v-card-title>{{ t('relationship.mood') }}</v-card-title>
          <v-card-text>
            <MoodTracker
              :entries="store.data.moods"
              :partner-a="profile.partnerA"
              :partner-b="profile.partnerB"
              :editable="editable"
              :locale="intlLocale"
              :labels="{ checkIn: L.checkIn, average: L.average, noEntry: L.noEntry }"
              @check-in="store.checkIn"
            />
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" md="7">
        <v-card border flat class="h-100" data-testid="relationship-expenses">
          <v-card-title class="d-flex align-center">
            {{ t('relationship.expenses') }}
            <v-spacer />
            <v-btn v-if="editable" size="small" variant="text" prepend-icon="mdi-plus" data-testid="expense-add" @click="expenseDialog = true">
              {{ t('relationship.addExpense') }}
            </v-btn>
          </v-card-title>
          <v-card-text>
            <ExpenseSplit
              :expenses="store.data.expenses"
              :partner-a="profile.partnerA"
              :partner-b="profile.partnerB"
              :currency="currency"
              :editable="editable"
              :locale="intlLocale"
              :labels="{ owes: L.owes, even: L.even, paid: L.paid, settle: L.settle, remove: L.remove, empty: L.noExpenses, share: L.share }"
              @settle="store.settle()"
              @remove="store.removeExpense"
            />
          </v-card-text>
        </v-card>
      </v-col>

      <v-col cols="12" md="7">
        <v-card border flat class="h-100" data-testid="relationship-notes">
          <v-card-title>{{ t('relationship.notes') }}</v-card-title>
          <v-card-text>
            <NoteBoard
              :notes="store.data.notes"
              :editable="editable"
              :locale="intlLocale"
              :labels="{ placeholder: L.notePlaceholder, add: L.add, pin: L.pin, unpin: L.unpin, remove: L.remove, empty: L.noNotes }"
              @add="store.addNote"
              @pin="store.pinNote"
              @remove="store.removeNote"
            />
          </v-card-text>
        </v-card>
      </v-col>
      <v-col cols="12" md="5">
        <v-card border flat class="h-100" data-testid="relationship-ideas">
          <v-card-title>{{ t('relationship.ideas') }}</v-card-title>
          <v-card-text>
            <BucketList
              :items="store.data.ideas"
              :editable="editable"
              :labels="{ all: L.all, done: L.done, placeholder: L.ideaPlaceholder, add: L.add, remove: L.remove, empty: L.noIdeas, date: L.date, trip: L.trip, experience: L.experience, home: L.home, food: L.food }"
              @add="store.addIdea"
              @toggle="store.toggleIdea"
              @remove="store.removeIdea"
            />
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>
    <v-skeleton-loader v-else-if="store.loading" type="card, card" />

    <!-- Profile -->
    <v-dialog v-model="profileDialog" max-width="480">
      <v-card :title="t('relationship.editProfile')">
        <v-form ref="profileFormRef" @submit.prevent="saveProfile">
          <v-card-text class="d-flex flex-column ga-3">
            <v-text-field v-model="profileForm.partnerA" :label="t('relationship.form.partnerA')" maxlength="60" :rules="[required]" />
            <v-text-field v-model="profileForm.partnerB" :label="t('relationship.form.partnerB')" maxlength="60" :rules="[required]" />
            <v-text-field v-model="profileForm.togetherSince" type="date" :max="today()" :label="t('relationship.form.togetherSince')" :rules="[required]" />
            <v-select v-model="profileForm.currency" :items="['CHF', 'EUR', 'USD', 'GBP']" :label="t('relationship.form.currency')" />
          </v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="profileDialog = false">{{ t('relationship.cancel') }}</v-btn>
            <v-btn type="submit" color="primary" :loading="store.saving">{{ t('relationship.save') }}</v-btn>
          </v-card-actions>
        </v-form>
      </v-card>
    </v-dialog>

    <!-- Date -->
    <v-dialog v-model="dateDialog" max-width="480">
      <v-card :title="t('relationship.addDate')">
        <v-form ref="dateFormRef" @submit.prevent="saveDate">
          <v-card-text class="d-flex flex-column ga-3">
            <v-text-field v-model="dateForm.title" :label="t('relationship.form.title')" maxlength="80" :rules="[required]" data-testid="date-title" />
            <v-text-field v-model="dateForm.date" type="date" :label="t('relationship.form.date')" :rules="[required]" />
            <v-select v-model="dateForm.kind" :items="kindItems" :label="t('relationship.form.kind')" />
            <v-switch v-model="dateForm.yearly" :label="t('relationship.form.yearly')" color="primary" hide-details />
            <v-textarea v-model="dateForm.notes" :label="t('relationship.form.notes')" maxlength="500" rows="2" />
          </v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="dateDialog = false">{{ t('relationship.cancel') }}</v-btn>
            <v-btn type="submit" color="primary" :loading="store.saving" data-testid="date-save">{{ t('relationship.save') }}</v-btn>
          </v-card-actions>
        </v-form>
      </v-card>
    </v-dialog>

    <!-- Expense -->
    <v-dialog v-model="expenseDialog" max-width="480">
      <v-card :title="t('relationship.addExpense')">
        <v-form ref="expenseFormRef" @submit.prevent="saveExpense">
          <v-card-text class="d-flex flex-column ga-3">
            <v-text-field v-model="expenseForm.title" :label="t('relationship.form.title')" maxlength="120" :rules="[required]" data-testid="expense-title" />
            <v-text-field
              v-model.number="expenseForm.amount"
              type="number"
              min="0.01"
              step="0.05"
              :suffix="currency"
              :label="t('relationship.form.amount')"
              :rules="[(v: number) => Number(v) > 0 || t('relationship.form.positive')]"
              data-testid="expense-amount"
            />
            <v-select v-model="expenseForm.paidBy" :items="partnerItems" :label="t('relationship.form.paidBy')" />
            <v-slider
              v-model="expenseForm.shareA"
              :min="0"
              :max="100"
              :step="5"
              thumb-label
              :label="t('relationship.form.share', { name: profile?.partnerA ?? 'A' })"
            />
            <v-text-field v-model="expenseForm.date" type="date" :max="today()" :label="t('relationship.form.date')" :rules="[required]" />
            <v-select v-model="expenseForm.category" :items="categoryItems" :label="t('relationship.form.category')" />
          </v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="expenseDialog = false">{{ t('relationship.cancel') }}</v-btn>
            <v-btn type="submit" color="primary" :loading="store.saving" data-testid="expense-save">{{ t('relationship.save') }}</v-btn>
          </v-card-actions>
        </v-form>
      </v-card>
    </v-dialog>
  </v-container>
</template>
