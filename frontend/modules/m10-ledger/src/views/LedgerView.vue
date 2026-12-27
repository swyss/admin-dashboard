<script setup lang="ts">
import type { LedgerEntryInput } from '@app/api'
import { CategoryBreakdown, KpiTile, LedgerTable, MonthSwitcher, TimeSeriesChart } from '@app/components'
import { useAuthStore } from '@app/core'
import { RepoBar } from '@app/repos'
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import messages from '../locales'
import { useLedgerStore } from '../store'

const { t, tm, locale } = useI18n()
const store = useLedgerStore()
const auth = useAuthStore()
const editable = computed(() => auth.canOperate)
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const L = computed(() => tm('ledger') as unknown as (typeof messages)['de'])
const currency = computed(() => store.data?.currency ?? 'CHF')
const money = (v: number) => new Intl.NumberFormat(intlLocale.value, { style: 'currency', currency: currency.value }).format(v)

onMounted(() => void store.load())
watch(
  () => store.month,
  () => void store.load(),
)

// Daily expenses of the month for the chart
const days = computed(() => {
  const [y, m] = store.month.split('-').map(Number)
  const count = new Date(y!, m!, 0).getDate()
  return Array.from({ length: count }, (_, i) => `${store.month}-${String(i + 1).padStart(2, '0')}`)
})
const daily = computed(() => days.value.map((d) => store.data?.byDay[d] ?? 0))
const yearMonths = computed(() => store.year?.months ?? [])

// -----------------------------------------------------------------------------
// Entry dialog
// -----------------------------------------------------------------------------
const dialog = ref(false)
const editId = ref<string | null>(null)
const today = () => new Date().toLocaleDateString('sv-SE')
const blank = (): LedgerEntryInput => ({ date: today(), description: '', category: 'Lebensmittel', amount: 0, kind: 'expense', account: '' })
const form = ref<LedgerEntryInput>(blank())
const formRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null)
function openAdd(): void {
  editId.value = null
  form.value = blank()
  dialog.value = true
}
function openEdit(id: string): void {
  const entry = store.data?.entries.find((e) => e.id === id)
  if (!entry) return
  editId.value = id
  form.value = { date: entry.date, description: entry.description, category: entry.category, amount: entry.amount, kind: entry.kind, account: entry.account }
  dialog.value = true
}
async function save(): Promise<void> {
  if (!formRef.value || !(await formRef.value.validate()).valid) return
  const body = { ...form.value, amount: Number(form.value.amount) }
  const ok = editId.value ? await store.update(editId.value, body) : await store.add(body)
  if (ok) dialog.value = false
}
const deleteId = ref<string | null>(null)
const deleteTitle = computed(() => store.data?.entries.find((e) => e.id === deleteId.value)?.description ?? '')
async function remove(): Promise<void> {
  const id = deleteId.value
  deleteId.value = null
  if (id) await store.remove(id)
}
const required = (v: unknown) => (v !== null && v !== undefined && String(v).trim() !== '') || t('ledger.required')
const kindItems = computed(() => (['expense', 'income'] as const).map((value) => ({ value, title: L.value.kinds[value] })))
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <h1 class="text-headline-small">{{ t('ledger.title') }}</h1>
      <MonthSwitcher v-model="store.month" :locale="intlLocale" :labels="L.month" />
      <v-chip v-if="!editable" size="small" variant="outlined" prepend-icon="mdi-eye">{{ t('ledger.readonlyHint') }}</v-chip>
      <v-spacer />
      <v-btn v-if="editable" color="primary" prepend-icon="mdi-plus" data-testid="ledger-add" @click="openAdd">{{ t('ledger.add') }}</v-btn>
      <v-btn prepend-icon="mdi-refresh" variant="text" :loading="store.loading" @click="store.load()">{{ t('ledger.reload') }}</v-btn>
    </div>

    <RepoBar repo-key="ledger" ns="ledger" @synced="store.load()" />
    <v-alert v-if="store.error" type="warning" variant="tonal" class="mb-4" closable :text="store.error" @click:close="store.error = null" />

    <template v-if="store.data">
      <v-row density="compact" class="mb-1">
        <v-col cols="12" sm="4">
          <v-card border flat class="pa-3" data-testid="ledger-kpi-expenses">
            <KpiTile :label="t('ledger.expenses')" :value="store.data.expenses" :display="money(store.data.expenses)" :trend="daily" />
          </v-card>
        </v-col>
        <v-col cols="12" sm="4">
          <v-card border flat class="pa-3">
            <KpiTile :label="t('ledger.income')" :value="store.data.income" :display="money(store.data.income)" />
          </v-card>
        </v-col>
        <v-col cols="12" sm="4">
          <v-card border flat class="pa-3">
            <KpiTile
              :label="t('ledger.balance')"
              :value="store.data.balance"
              :display="money(store.data.balance)"
              :status="store.data.balance >= 0 ? 'ok' : 'error'"
            />
          </v-card>
        </v-col>
      </v-row>
      <v-row density="compact">
        <v-col cols="12" lg="8">
          <v-card border flat class="h-100" data-testid="ledger-entries">
            <v-card-title>{{ t('ledger.entries') }}</v-card-title>
            <v-card-text>
              <LedgerTable
                :entries="store.data.entries"
                :currency="currency"
                :editable="editable"
                :locale="intlLocale"
                :labels="L.table"
                @edit="openEdit"
                @remove="(id: string) => (deleteId = id)"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" lg="4">
          <v-card border flat class="mb-3">
            <v-card-title>{{ t('ledger.byCategory') }}</v-card-title>
            <v-card-text>
              <CategoryBreakdown :categories="store.data.byCategory" :currency="currency" :locale="intlLocale" :empty-label="t('ledger.noExpenses')" />
            </v-card-text>
          </v-card>
          <v-card border flat>
            <v-card-title>{{ t('ledger.perDay') }}</v-card-title>
            <v-card-text>
              <TimeSeriesChart
                :times="days"
                :series="[{ name: t('ledger.expenses'), values: daily, color: 'primary', type: 'bar' }]"
                :unit="currency"
                :y-min="0"
                :height="160"
                :decimals="2"
                time-format="day"
                :label="t('ledger.perDay')"
                :locale="intlLocale"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col v-if="store.year" cols="12">
          <v-card border flat>
            <v-card-title>{{ t('ledger.year', { year: store.year.year }) }}</v-card-title>
            <v-card-text>
              <TimeSeriesChart
                :times="yearMonths.map((m) => `${m.month}-01`)"
                :series="[
                  { name: t('ledger.expenses'), values: yearMonths.map((m) => m.expenses), color: 'error', type: 'bar' },
                  { name: t('ledger.income'), values: yearMonths.map((m) => m.income), color: 'success', type: 'bar' },
                ]"
                :unit="currency"
                :y-min="0"
                :height="200"
                :decimals="0"
                time-format="month"
                :label="t('ledger.year', { year: store.year.year })"
                :locale="intlLocale"
              />
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>
    </template>
    <v-skeleton-loader v-else-if="store.loading" type="card, card" />

    <v-dialog v-model="dialog" max-width="520">
      <v-card :title="editId ? t('ledger.edit') : t('ledger.add')">
        <v-form ref="formRef" @submit.prevent="save">
          <v-card-text class="d-flex flex-column ga-3">
            <div class="d-flex ga-3">
              <v-text-field v-model="form.date" type="date" :label="L.form.date" :rules="[required]" />
              <v-select v-model="form.kind" :items="kindItems" :label="L.form.kind" />
            </div>
            <v-text-field v-model="form.description" :label="L.form.description" maxlength="120" :rules="[required]" data-testid="ledger-description" />
            <div class="d-flex ga-3">
              <v-combobox v-model="form.category" :items="store.year?.categories ?? []" :label="L.form.category" maxlength="40" :rules="[required]" />
              <v-text-field
                v-model.number="form.amount"
                type="number"
                min="0.01"
                step="0.05"
                :suffix="currency"
                :label="L.form.amount"
                :rules="[(v: number) => Number(v) > 0 || t('ledger.positive')]"
                data-testid="ledger-amount"
              />
            </div>
            <v-text-field v-model="form.account" :label="L.form.account" maxlength="40" />
          </v-card-text>
          <v-card-actions>
            <v-spacer />
            <v-btn variant="text" @click="dialog = false">{{ t('ledger.cancel') }}</v-btn>
            <v-btn type="submit" color="primary" :loading="store.saving" data-testid="ledger-save">{{ t('ledger.save') }}</v-btn>
          </v-card-actions>
        </v-form>
      </v-card>
    </v-dialog>

    <v-dialog :model-value="deleteId !== null" max-width="420" @update:model-value="(open: boolean) => !open && (deleteId = null)">
      <v-card :title="t('ledger.delete')" :text="t('ledger.deleteConfirm', { title: deleteTitle })">
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="deleteId = null">{{ t('ledger.cancel') }}</v-btn>
          <v-btn color="error" variant="flat" @click="remove">{{ t('ledger.delete') }}</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-container>
</template>
