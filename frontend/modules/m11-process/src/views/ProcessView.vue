<script setup lang="ts">
import type { ProcessCommand } from '@app/api'
import {
  BatchProgress,
  ControlValve,
  ConveyorBelt,
  FlowMeter,
  HeatExchanger,
  InterlockList,
  MixerTank,
  MotorDrive,
  PidFaceplate,
  PipeSegment,
  SequenceSteps,
  SiloLevel,
  TimeSeriesChart,
  formatTime,
} from '@app/components'
import { useAuthStore, usePolling } from '@app/core'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import messages from '../locales'
import { useProcessStore } from '../store'

const { t, tm, locale } = useI18n()
const auth = useAuthStore()
const store = useProcessStore()
const intlLocale = computed(() => (locale.value === 'de' ? 'de-CH' : 'en'))
const L = computed(() => tm('process.labels') as unknown as (typeof messages.de)['labels'])
const editable = computed(() => auth.canOperate)

usePolling(store.load, 1000)

const s = computed(() => store.state)
const e = computed(() => store.state?.equipment)
const batchState = computed(() => s.value?.batch.state ?? 'idle')

/** Commands offered for the current batch state */
const commands = computed<ProcessCommand[]>(() => {
  switch (batchState.value) {
    case 'running':
      return ['hold', 'abort']
    case 'held':
      return ['resume', 'abort']
    case 'aborted':
      return ['reset']
    default:
      return ['start']
  }
})
const COMMAND_ICONS: Record<ProcessCommand, string> = {
  start: 'mdi-play',
  hold: 'mdi-pause',
  resume: 'mdi-play-pause',
  abort: 'mdi-stop',
  reset: 'mdi-restore',
}
const confirmAbort = ref(false)

async function run(cmd: ProcessCommand): Promise<void> {
  if (cmd === 'abort' && !confirmAbort.value) {
    confirmAbort.value = true
    return
  }
  confirmAbort.value = false
  await store.command(cmd)
}

const trendTimes = computed(() => store.trend.map((p) => p.time))
const trendSeries = computed(() => [
  { name: t('process.trendSeries.temperature'), values: store.trend.map((p) => p.temperature), color: 'error' },
  { name: t('process.trendSeries.level'), values: store.trend.map((p) => p.level), color: 'info', type: 'area' as const, axis: 'right' as const },
])
</script>

<template>
  <v-container fluid class="pa-4 pa-md-6">
    <div class="d-flex flex-wrap align-center ga-3 mb-4">
      <div>
        <h1 class="text-headline-small">{{ t('process.title') }}</h1>
        <div class="text-body-small text-medium-emphasis">{{ t('process.subtitle') }}</div>
      </div>
      <v-chip v-if="s" size="small" variant="tonal" prepend-icon="mdi-fast-forward">{{ t('process.timeFactor', { factor: s.timeFactor }) }}</v-chip>
      <v-chip v-if="!editable" size="small" variant="outlined" prepend-icon="mdi-eye">{{ t('process.readonlyHint') }}</v-chip>
      <v-spacer />
      <template v-if="editable && s">
        <v-btn
          v-for="cmd in commands"
          :key="cmd"
          :color="cmd === 'abort' ? 'error' : cmd === 'start' || cmd === 'resume' ? 'primary' : undefined"
          :variant="cmd === 'abort' ? 'outlined' : 'flat'"
          :prepend-icon="COMMAND_ICONS[cmd]"
          :loading="store.busy"
          :disabled="!s.enabled"
          :data-testid="`process-${cmd}`"
          @click="run(cmd)"
        >
          {{ t(`process.commands.${cmd}`) }}
        </v-btn>
      </template>
    </div>

    <v-alert v-if="store.error" type="error" variant="tonal" density="compact" class="mb-3" closable data-testid="process-error" @click:close="store.error = null">
      {{ store.error }}
    </v-alert>
    <v-alert v-if="s && !s.enabled" type="info" variant="tonal" density="compact" class="mb-3">{{ t('process.simulationOff') }}</v-alert>
    <v-alert v-if="confirmAbort" type="warning" variant="tonal" class="mb-3">
      {{ t('process.abortConfirm', { batch: s?.batch.id }) }}
      <template #append>
        <v-btn variant="text" @click="confirmAbort = false">{{ t('process.cancel') }}</v-btn>
        <v-btn color="error" variant="flat" data-testid="process-abort-confirm" @click="run('abort')">{{ t('process.confirm') }}</v-btn>
      </template>
    </v-alert>

    <template v-if="s && e">
      <!-- Process image -->
      <v-card border flat class="mb-4" data-testid="process-image">
        <v-card-text>
          <div class="pimg">
            <section class="pimg__area">
              <h2 class="pimg__title">{{ t('process.areas.feed') }}</h2>
              <FlowMeter
                :value="e.feedFlow.value"
                :total="e.feedFlow.total"
                unit="m³/h"
                :max="20"
                :low-cut="0.1"
                tag="FIT-101"
                :label="t('process.equipment.feedFlow')"
                :locale="intlLocale"
                :labels="L.flow"
              />
              <div class="pimg__row">
                <MotorDrive v-bind="e.feedPump" :size="84" :label="t('process.equipment.feedPump')" :locale="intlLocale" :labels="L.equipment" />
                <ControlValve
                  :position="e.inletValve.position"
                  :mode="e.inletValve.mode"
                  :size="110"
                  :label="t('process.equipment.inletValve')"
                  :locale="intlLocale"
                  :labels="L.valve"
                />
              </div>
              <PipeSegment :length="220" :flowing="e.feedFlow.value > 0.1" :rate="e.feedFlow.value / 20" color="info" />
              <SiloLevel
                v-bind="e.silo"
                :width="96"
                :height="160"
                :label="t('process.equipment.silo')"
                :locale="intlLocale"
                :labels="L.silo"
              />
            </section>

            <section class="pimg__area pimg__area--center">
              <h2 class="pimg__title">{{ t('process.areas.reactor') }}</h2>
              <MixerTank
                :level="e.reactor.level"
                :capacity="e.reactor.capacity"
                :temperature="e.reactor.temperature"
                :agitator-running="e.reactor.agitatorRunning"
                :agitator-speed="e.reactor.agitatorSpeed"
                :heating="e.reactor.heating"
                :cooling="e.reactor.cooling"
                :width="200"
                :height="260"
                :label="t('process.equipment.reactor')"
                :locale="intlLocale"
                :labels="L.mixer"
              />
              <MotorDrive v-bind="e.agitator" :size="84" :label="t('process.equipment.agitator')" :locale="intlLocale" :labels="L.equipment" />
            </section>

            <section class="pimg__area">
              <h2 class="pimg__title">{{ t('process.areas.heating') }}</h2>
              <HeatExchanger v-bind="e.heatExchanger" :width="280" :label="t('process.equipment.exchanger')" :locale="intlLocale" :labels="L.exchanger" />
              <ControlValve
                :position="e.heatingValve.position"
                :setpoint="e.heatingValve.setpoint"
                :mode="e.heatingValve.mode"
                :size="120"
                :label="t('process.equipment.heatingValve')"
                :locale="intlLocale"
                :labels="L.valve"
              />
            </section>
          </div>

          <v-divider class="my-3" />
          <section class="pimg__filling">
            <h2 class="pimg__title">{{ t('process.areas.filling') }}</h2>
            <ControlValve :position="e.outletValve.position" :mode="e.outletValve.mode" :size="100" :label="t('process.equipment.outletValve')" :locale="intlLocale" :labels="L.valve" />
            <PipeSegment :length="120" :flowing="e.conveyor.running" color="info" />
            <ConveyorBelt v-bind="e.conveyor" :length="380" :label="t('process.equipment.conveyor')" :locale="intlLocale" :labels="L.conveyor" />
            <div class="pimg__produced">
              <div class="text-body-small text-medium-emphasis">{{ t('process.produced') }}</div>
              <div class="text-headline-small" data-testid="process-produced">{{ s.batch.produced }}</div>
            </div>
          </section>
        </v-card-text>
      </v-card>

      <v-row>
        <v-col cols="12" lg="4">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('process.batch') }}</v-card-title>
            <v-card-text>
              <BatchProgress
                :batch-id="s.batch.id"
                :recipe="s.batch.recipe"
                :state="s.batch.state"
                :phases="s.batch.phases"
                :started-at="s.batch.startedAt"
                :estimated-end="s.batch.estimatedEnd"
                :locale="intlLocale"
                :labels="L.batch"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" lg="8">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('process.loops') }}</v-card-title>
            <v-card-text class="d-flex flex-wrap ga-4">
              <PidFaceplate
                v-for="loop in s.loops"
                :key="loop.tag"
                :tag="loop.tag"
                :label="loop.label"
                :pv="loop.pv"
                :sp="loop.sp"
                :out="loop.out"
                :mode="loop.mode"
                :unit="loop.unit"
                :min="loop.min"
                :max="loop.max"
                :alarm-high="loop.alarmHigh ?? null"
                :step="loop.unit === '°C' ? 1 : 0.5"
                :editable="editable"
                :locale="intlLocale"
                :labels="L.pid"
                :data-testid="`loop-${loop.tag}`"
                @update:sp="(v: number) => store.updateLoop(loop.tag, { sp: v })"
                @update:out="(v: number) => store.updateLoop(loop.tag, { out: v })"
                @update:mode="(v: string) => store.updateLoop(loop.tag, { mode: v === 'manual' ? 'manual' : 'auto' })"
              />
              <div class="flex-grow-1" style="min-width: 280px">
                <div class="text-title-small mb-1">{{ t('process.trend') }}</div>
                <TimeSeriesChart
                  :times="trendTimes"
                  :series="trendSeries"
                  :height="200"
                  unit="°C"
                  right-unit="%"
                  :y-min="0"
                  :y-max="100"
                  :right-min="0"
                  :right-max="100"
                  time-format="time"
                  :locale="intlLocale"
                />
              </div>
            </v-card-text>
          </v-card>
        </v-col>

        <v-col cols="12" md="6" lg="4">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('process.sequence') }}</v-card-title>
            <v-card-text>
              <SequenceSteps :steps="s.steps" :labels="L.steps" data-testid="process-steps" />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" md="6" lg="4">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('process.interlocks') }}</v-card-title>
            <v-card-text class="d-flex flex-column ga-4">
              <InterlockList
                :items="s.startInterlocks"
                :title="t('process.startInterlocks')"
                :can-bypass="auth.isAdmin"
                :labels="L.interlocks"
                data-testid="interlocks-start"
                @bypass="(id: string, v: boolean) => store.bypass(id, v)"
              />
              <InterlockList
                :items="s.agitatorInterlocks"
                :title="t('process.agitatorInterlocks')"
                :can-bypass="auth.isAdmin"
                :labels="L.interlocks"
                @bypass="(id: string, v: boolean) => store.bypass(id, v)"
              />
            </v-card-text>
          </v-card>
        </v-col>
        <v-col cols="12" lg="4">
          <v-card border flat class="h-100">
            <v-card-title>{{ t('process.events') }}</v-card-title>
            <v-card-text>
              <div v-if="s.events.length === 0" class="text-medium-emphasis">{{ t('process.noEvents') }}</div>
              <ul class="pevents" data-testid="process-events">
                <li v-for="(ev, i) in s.events.slice(0, 12)" :key="i">
                  <span class="pevents__time">{{ formatTime(ev.at, 'time', intlLocale) }}</span>
                  <span class="pevents__user">{{ ev.user }}</span>
                  <span>{{ ev.message }}</span>
                </li>
              </ul>
            </v-card-text>
          </v-card>
        </v-col>
      </v-row>
    </template>
    <v-skeleton-loader v-else type="image, card" />
  </v-container>
</template>

<style scoped>
.pimg {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
  align-items: start;
}
.pimg__area {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.pimg__row {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 16px;
}
.pimg__title {
  align-self: stretch;
  font-size: 0.8125rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  opacity: 0.7;
}
.pimg__filling {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}
.pimg__filling .pimg__title {
  flex-basis: 100%;
}
.pimg__produced {
  margin-left: auto;
  text-align: right;
}
.pevents {
  list-style: none;
  margin: 0;
  padding: 0;
  font-size: 0.8125rem;
}
.pevents li {
  display: flex;
  gap: 8px;
  padding: 3px 0;
  border-bottom: 1px solid rgba(var(--v-theme-on-surface), 0.06);
}
.pevents__time {
  font-variant-numeric: tabular-nums;
  opacity: 0.65;
}
.pevents__user {
  font-weight: 600;
}
</style>
