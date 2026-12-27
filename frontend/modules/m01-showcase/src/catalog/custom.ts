import {
  ActivityGrid,
  AirQualityCard,
  AirQualityIndex,
  AlarmList,
  AuditTimeline,
  Barometer,
  BatchProgress,
  BatteryIndicator,
  BridgePairing,
  BucketList,
  CalendarView,
  CategoryBreakdown,
  CircularRangeSlider,
  CodeStudio,
  ColorWheel,
  CommitHistory,
  ConnectionCard,
  ConnectionStateBar,
  ControlValve,
  ConveyorBelt,
  CoreLoadGrid,
  DailyForecast,
  DatastoreStatus,
  DateCountdownList,
  DeviceConfigForm,
  DeviceStatusChip,
  DeviceTile,
  DeviceTree,
  DigitalDigit,
  DiskUsageList,
  DueTodoList,
  EnergyFlow,
  EntityTile,
  EventCard,
  EventEditor,
  ExpenseSplit,
  FileTree,
  FlowMeter,
  ForecastComparison,
  FreshnessIndicator,
  HeatExchanger,
  HourlyForecast,
  InterfaceList,
  InterlockList,
  KpiTile,
  LedgerTable,
  LightControl,
  LinearGauge,
  LocationSearch,
  LockControl,
  LogViewer,
  MarkdownEditor,
  MarkdownView,
  MatrixHeatmap,
  MemoryBar,
  MiniCalendar,
  MixerTank,
  MonthSwitcher,
  MoodTracker,
  MotorDrive,
  NetworkGraph,
  NoteBoard,
  PairingPanel,
  PermissionMatrix,
  PidFaceplate,
  PipeSegment,
  PlannerAgenda,
  PlannerCalendar,
  PlannerMonth,
  PlannerTimeGrid,
  PlantCard,
  PollenForecast,
  PortTable,
  PrecipitationChart,
  PresenceList,
  PriceForecast,
  ProbeList,
  ProcessSymbol,
  ProcessTable,
  PropertyList,
  RadialGauge,
  RealtimeTrend,
  RecurrencePicker,
  RepoStatusCard,
  RoomCard,
  RotaryKnob,
  SankeyDiagram,
  SceneGrid,
  SequenceSteps,
  SetpointControl,
  ShadeControl,
  SiloLevel,
  SourceStatusList,
  Sparkline,
  StackLight,
  StateOfCharge,
  StatusHistoryBar,
  StatusLed,
  SunTimes,
  TagCloud,
  TankLevel,
  TaskListEditor,
  TemperatureChart,
  TextDiff,
  ThermometerGauge,
  ThermostatControl,
  ThermostatDial,
  ThroughputChart,
  TimeSeriesChart,
  TodoList,
  TodoQuickAdd,
  TogetherCounter,
  toOffsetIso,
  UvIndexMeter,
  VendorBadge,
  WasteSchedule,
  WeatherCard,
  WeatherNow,
  WeatherWarnings,
  WindCompass,
} from '@app/components'
import type { Component } from 'vue'
import type { CatalogEntry, CustomDescriptor } from './types'

// -----------------------------------------------------------------------------
// Sample data
// -----------------------------------------------------------------------------


const smartLamp = {
  id: 'hue:sofa',
  vendor: 'hue' as const,
  name: 'Sofa Lampe',
  room: 'Wohnzimmer',
  kind: 'light' as const,
  online: true,
  capabilities: ['on', 'off', 'brightness', 'color_temp', 'color'] as ('on' | 'off' | 'brightness' | 'color_temp' | 'color')[],
  state: { on: true, brightness: 63, colorTemp: 2700, colorTempMin: 2000, colorTempMax: 6500, battery: null },
}
const smartScenes = [
  { id: 'hue:relax', vendor: 'hue' as const, name: 'Entspannen', room: 'Wohnzimmer', colors: ['#ffb46b', '#ff8a3d', '#c86bfa'] },
  { id: 'hue:read', vendor: 'hue' as const, name: 'Lesen', room: 'Wohnzimmer', colors: ['#fff4e0'] },
  { id: 'smartthings:night', vendor: 'smartthings' as const, name: 'Gute Nacht', room: null, colors: ['#1a237e'] },
  { id: 'smartthings:away', vendor: 'smartthings' as const, name: 'Abwesend', room: null, colors: [] },
]
const sequenceSample = [
  { id: 's0', name: 'Initial state', state: 'done', transition: 'Start AND interlocks OK' },
  { id: 's1', name: 'Fill water', state: 'done', transition: 'LIT-101 >= 40 %' },
  { id: 's2', name: 'Heat to 65 °C', state: 'active', elapsedS: 312, durationS: 900, transition: 'TIC-101 >= SP - 0.5' },
  { id: 's3', name: 'Dose culture', state: 'pending', transition: 'FQ-102 = 12 L' },
  { id: 's4', name: 'Ferment', state: 'pending' },
]
const interlockSample = [
  { id: 'estop', name: 'Emergency stop released', ok: true },
  { id: 'lid', name: 'Manhole closed', ok: true, detail: 'ZS-101' },
  { id: 'level', name: 'Level above agitator', ok: false, detail: 'LIT-101 = 18 % (min. 25 %)' },
  { id: 'motor', name: 'Motor protection OK', ok: true },
]
const batchSample = [
  { id: 'charge', name: 'Charge', state: 'done', progress: 1 },
  { id: 'heat', name: 'Heat', state: 'done', progress: 1 },
  { id: 'react', name: 'React', state: 'active', progress: 0.45 },
  { id: 'cool', name: 'Cool', state: 'pending', progress: 0 },
  { id: 'discharge', name: 'Discharge', state: 'pending', progress: 0 },
]
const heatmapData = Array.from({ length: 6 }, (_, r) =>
  Array.from({ length: 10 }, (_, c) => Number((3.25 + Math.sin(r + c / 2) * 0.08 + (r * c) / 600).toFixed(3))),
)

const activityData = Array.from({ length: 182 }, (_, i) => {
  const date = new Date(Date.UTC(2026, 5, 1) + i * 86_400_000)
  const weekend = [0, 6].includes(date.getUTCDay())
  return { date: date.toISOString().slice(0, 10), count: Math.max(0, Math.round((Math.sin(i / 9) + 1) * (weekend ? 1.5 : 5) + ((i * 7) % 5) - 2)) }
})

const sankeyNodes = [
  { id: 'pv', name: 'PV' },
  { id: 'grid', name: 'Grid import' },
  { id: 'battery', name: 'Battery' },
  { id: 'house', name: 'Household' },
  { id: 'heatpump', name: 'Heat pump' },
  { id: 'ev', name: 'EV charger' },
  { id: 'export', name: 'Grid export' },
]
const sankeyLinks = [
  { source: 'pv', target: 'house', value: 8.2 },
  { source: 'pv', target: 'battery', value: 6.5 },
  { source: 'pv', target: 'export', value: 4.1 },
  { source: 'pv', target: 'heatpump', value: 3.4 },
  { source: 'grid', target: 'heatpump', value: 2.2 },
  { source: 'grid', target: 'ev', value: 5.6 },
  { source: 'battery', target: 'house', value: 4.3 },
  { source: 'battery', target: 'ev', value: 1.9 },
]

const networkNodes = [
  { id: 'scada', label: 'SCADA', group: 'Control', size: 16 },
  { id: 'historian', label: 'Historian', group: 'Control', size: 12 },
  { id: 'fw', label: 'Firewall', group: 'Network', size: 12 },
  { id: 'sw1', label: 'Switch A', group: 'Network', size: 10 },
  { id: 'sw2', label: 'Switch B', group: 'Network', size: 10 },
  ...Array.from({ length: 5 }, (_, i) => ({ id: `plc${i}`, label: `PLC ${i + 1}`, group: 'Field', size: 9 })),
  ...Array.from({ length: 8 }, (_, i) => ({ id: `io${i}`, label: `IO ${i + 1}`, group: 'Devices', size: 6 })),
]
const networkLinks = [
  { source: 'scada', target: 'fw', weight: 3 },
  { source: 'historian', target: 'fw', weight: 2 },
  { source: 'fw', target: 'sw1', weight: 3 },
  { source: 'fw', target: 'sw2', weight: 3 },
  ...Array.from({ length: 5 }, (_, i) => ({ source: i < 3 ? 'sw1' : 'sw2', target: `plc${i}`, weight: 2 })),
  ...Array.from({ length: 8 }, (_, i) => ({ source: `plc${i % 5}`, target: `io${i}`, weight: 1 })),
]

const trendSeries = [
  { name: 'Setpoint', color: '#9e9e9e', values: Array.from({ length: 60 }, () => 50) },
  { name: 'Actual', color: 'primary', values: Array.from({ length: 60 }, (_, i) => 50 + Math.sin(i / 5) * 12 + Math.cos(i / 2) * 3) },
]

// Home dashboard samples (relative to today so the demo always looks current)
const now = new Date()
const at = (dayOffset: number, hour = 0, minute = 0) =>
  new Date(now.getFullYear(), now.getMonth(), now.getDate() + dayOffset, hour, minute)
const calendarEvents = [
  { id: 'c1', title: 'Daily Stand-up', start: at(0, 9), end: at(0, 9, 15), allDay: false, color: '#43a047' },
  { id: 'c2', title: 'Training', start: at(0, 18), end: at(0, 19, 30), allDay: false, color: '#1e88e5', location: 'Sporthalle' },
  { id: 'c3', title: 'Zahnarzt', start: at(2, 10), end: at(2, 11), allDay: false, color: '#1e88e5' },
  { id: 'c4', title: 'Sprint Review', start: at(2, 10, 30), end: at(2, 11, 30), allDay: false, color: '#43a047' },
  { id: 'c5', title: 'Grüngut', start: at(3), end: at(4), allDay: true, color: '#fb8c00' },
  { id: 'c6', title: 'Ferien', start: at(8), end: at(12), allDay: true, color: '#8e24aa' },
  { id: 'c7', title: 'Release', start: at(-3, 14), end: at(-3, 16), allDay: false, color: '#e53935' },
]
const isoDay = (offset: number) => {
  const d = at(offset)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
// Planner: appointments as returned by GET /calendar (timed with offset, all-day as dates)
const plannerEvents = [
  { id: 'p1', title: 'Teammeeting', start: toOffsetIso(at(0, 9)), end: toOffsetIso(at(0, 10)), allDay: false, color: '#43a047', recurring: true },
  { id: 'p2', title: 'Zahnarzt', start: toOffsetIso(at(0, 9, 30)), end: toOffsetIso(at(0, 10, 15)), allDay: false, location: 'Praxis Dr. Meier' },
  { id: 'p3', title: 'Mittagessen mit Lea', start: toOffsetIso(at(1, 12)), end: toOffsetIso(at(1, 13, 30)), allDay: false, color: '#fb8c00' },
  { id: 'p4', title: 'Joggen', start: toOffsetIso(at(2, 18)), end: toOffsetIso(at(2, 19)), allDay: false, color: '#00897b', recurring: true },
  { id: 'p5', title: 'Skiferien', start: isoDay(5), end: isoDay(9), allDay: true, color: '#8e24aa', location: 'Arosa' },
  { id: 'p6', title: 'Abfall Papier', start: isoDay(3), end: isoDay(4), allDay: true, color: '#6d4c41', recurring: true },
  { id: 'p7', title: 'Feiertag', start: isoDay(-2), end: isoDay(-1), allDay: true, color: 'secondary', readonly: true, source: 'home' },
]
const plannerTodos = [
  { id: 'q1', text: 'Steuererklärung einreichen', done: false, due: isoDay(-3), priority: 'high' as const, listTitle: 'Administration' },
  { id: 'q2', text: 'Velo-Service buchen', done: false, due: isoDay(0), listTitle: 'Haushalt' },
  { id: 'q3', text: 'Geschenk für Mia', done: true, due: isoDay(0), listTitle: 'Privat' },
  { id: 'q4', text: 'Skipass kaufen', done: false, due: isoDay(3), priority: 'medium' as const, listTitle: 'Privat' },
  { id: 'q5', text: 'Pflanzen düngen', done: false, due: isoDay(1), priority: 'low' as const, listTitle: 'Haushalt' },
]
const plannerDraft = {
  title: 'Coiffeur',
  allDay: false,
  startDate: isoDay(1),
  startTime: '16:00',
  endDate: isoDay(1),
  endTime: '17:00',
  location: 'Salon Rosa',
  description: '',
  color: '#e53935',
  repeat: { freq: 'monthly' as const, interval: 1, until: null, count: 6, weekdays: null },
}
const todoItems = [
  { id: 't1', summary: 'Filter Dunstabzug wechseln', status: 'needs_action', due: isoDay(-2) },
  { id: 't2', summary: 'Velo-Service buchen', status: 'needs_action', due: isoDay(0) },
  { id: 't3', summary: 'Steuererklärung', status: 'needs_action', due: isoDay(14) },
  { id: 't4', summary: 'Batterien Rauchmelder', status: 'needs_action' },
  { id: 't5', summary: 'Fenster putzen', status: 'completed' },
]
const weatherConditions = ['sunny', 'partlycloudy', 'cloudy', 'rainy', 'snowy', 'lightning-rainy', 'fog'] as const
const weatherSample = {
  location: 'Zürich',
  temperature: 6.4,
  apparentTemperature: 4.1,
  humidity: 72,
  pressure: 1018,
  windSpeed: 14,
  windBearing: 240,
  uvIndex: 1,
  daily: weatherConditions.map((condition, i) => ({
    datetime: at(i, 12).toISOString(),
    condition,
    temperature: 7 + ((i * 3) % 6),
    templow: -1 + ((i * 2) % 5),
    precipitationProbability: ['rainy', 'snowy', 'lightning-rainy'].includes(condition) ? 70 : 10,
  })),
  hourly: Array.from({ length: 12 }, (_, i) => ({
    datetime: new Date(now.getTime() + i * 3_600_000).toISOString(),
    condition: i < 4 ? 'partlycloudy' : i < 8 ? 'rainy' : 'cloudy',
    temperature: 6 + Math.round(Math.sin(i / 3) * 3),
    precipitationProbability: i >= 4 && i < 8 ? 60 : 5,
  })),
}


// Operations samples
const minutesAgo = (m: number) => new Date(now.getTime() - m * 60_000).toISOString()
const alarmSamples = [
  { id: 'a1', severity: 'critical', message: 'Discharge pressure high', source: 'P-101', time: minutesAgo(3) },
  { id: 'a2', severity: 'warning', message: 'Battery temperature 41 °C', source: 'BAT-1', time: minutesAgo(12) },
  { id: 'a3', severity: 'info', message: 'Maintenance window starts at 22:00', source: 'System', time: minutesAgo(40) },
  { id: 'a4', severity: 'warning', message: 'Tank T-01 level low', source: 'T-01', time: minutesAgo(95), acknowledged: true },
]
const historyBuckets = Array.from({ length: 48 }, (_, i) => ({
  label: new Date(now.getTime() - (47 - i) * 1_800_000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
  state: i === 17 ? 'error' : i === 16 || i === 33 ? 'warning' : i === 47 ? 'unknown' : 'ok',
}))
const kpiTrend = Array.from({ length: 24 }, (_, i) => 30 + Math.sin(i / 3) * 8 + i * 0.6)
const deviceProperties = [
  { label: 'Device', value: 'Inverter SE10K' },
  { label: 'Serial number', value: '7E1A-44C2-9F01', mono: true, copyable: true },
  { label: 'Firmware', value: '4.18.32', mono: true },
  { label: 'IP address', value: '10.20.4.17', mono: true, copyable: true },
  { label: 'Rated power', value: 10, unit: 'kW' },
  { label: 'Efficiency', value: 97.64, unit: '%' },
  { label: 'Grid-tied', value: true },
  { label: 'Last service', value: null },
]
const logSamples = [
  { time: minutesAgo(9), level: 'info', source: 'mqtt', message: 'Connected to broker 10.20.0.5:8883 (TLS)' },
  { time: minutesAgo(8), level: 'debug', source: 'modbus', message: 'Poll 12 registers from unit 1 in 38 ms' },
  { time: minutesAgo(6), level: 'warning', source: 'modbus', message: 'Slow response from unit 3 (1.8 s)' },
  { time: minutesAgo(5), level: 'error', source: 'modbus', message: 'Timeout reading unit 3, retry 1/3' },
  { time: minutesAgo(5), level: 'info', source: 'modbus', message: 'Unit 3 recovered' },
  { time: minutesAgo(2), level: 'debug', source: 'scheduler', message: 'Next export at 12:00' },
  { time: minutesAgo(1), level: 'info', source: 'api', message: 'Setpoint P-101 changed to 55 % by admin' },
]

// Home samples
const wasteSamples = [
  { date: isoDay(1), type: 'Grüngut', color: 'success' },
  { date: isoDay(3), type: 'Kehricht', color: '#757575' },
  { date: isoDay(6), type: 'Papier', color: 'info' },
  { date: isoDay(10), type: 'Karton', color: 'warning' },
  { date: isoDay(17), type: 'Kehricht', color: '#757575' },
]
const dayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate())
const priceSamples = Array.from({ length: 24 }, (_, h) => ({
  start: new Date(dayStart.getTime() + h * 3_600_000).toISOString(),
  price: Number((22 + Math.cos(((h - 3) / 24) * 2 * Math.PI) * 6 - (h >= 11 && h <= 15 ? 9 : 0) + (h >= 18 && h <= 20 ? 5 : 0)).toFixed(1)),
}))
const presenceSamples = [
  { id: 'p1', name: 'Andrea Keller', state: 'home', since: minutesAgo(130) },
  { id: 'p2', name: 'Marco Keller', state: 'Arbeit', since: minutesAgo(260) },
  { id: 'p3', name: 'Lea Keller', state: 'not_home', since: minutesAgo(45) },
]

const hourFormat = (v: number) => `${String(Math.floor(v)).padStart(2, '0')}:${v % 1 ? '30' : '00'}`

// -----------------------------------------------------------------------------
// Descriptors
// -----------------------------------------------------------------------------
type Def = CustomDescriptor & { component: Component; name: string }

const zonesDefault = [
  { from: 0, to: 60, color: 'success' },
  { from: 60, to: 85, color: 'warning' },
  { from: 85, to: 100, color: 'error' },
]


// -----------------------------------------------------------------------------
// Sample data: weather, network, system, relationship, automation
// -----------------------------------------------------------------------------
const H0 = Date.UTC(2026, 11, 20, 6)
const hourIso = (i: number) => new Date(H0 + i * 3_600_000).toISOString()
const hourlySamples = Array.from({ length: 36 }, (_, i) => ({
  time: hourIso(i),
  temperature: Number((1.5 + 4 * Math.sin(((i - 3) / 24) * 2 * Math.PI)).toFixed(1)),
  apparentTemperature: Number((-1.5 + 4 * Math.sin(((i - 3) / 24) * 2 * Math.PI)).toFixed(1)),
  precipitation: [0, 0, 0.2, 0.8, 1.6, 0.9, 0.3][i % 7] ?? 0,
  precipitationProbability: [5, 10, 35, 70, 85, 60, 25][i % 7] ?? 0,
  windSpeed: 8 + (i % 5) * 2,
  condition: (['cloudy', 'rainy', 'rainy', 'pouring', 'cloudy', 'partlycloudy'] as const)[i % 6],
  isDay: (i + 6) % 24 >= 8 && (i + 6) % 24 < 17,
}))
const dailySamples = [
  { date: '2026-12-20', condition: 'rainy', temperatureMax: 4.1, temperatureMin: -0.5, precipitationProbabilityMax: 80 },
  { date: '2026-12-21', condition: 'cloudy', temperatureMax: 5, temperatureMin: 0.1, precipitationProbabilityMax: 10 },
  { date: '2026-12-22', condition: 'sunny', temperatureMax: 6.2, temperatureMin: -2, precipitationProbabilityMax: 0 },
  { date: '2026-12-23', condition: 'snowy', temperatureMax: 1, temperatureMin: -3.4, precipitationProbabilityMax: 90 },
  { date: '2026-12-24', condition: 'partlycloudy', temperatureMax: 3.3, temperatureMin: -1.1, precipitationProbabilityMax: 20 },
  { date: '2026-12-25', condition: 'fog', temperatureMax: 2.2, temperatureMin: 0, precipitationProbabilityMax: 5 },
  { date: '2026-12-26', condition: 'lightning-rainy', temperatureMax: 7.5, temperatureMin: 2.1, precipitationProbabilityMax: 70 },
]
const pollenSamples = [
  { date: '2026-04-10', birch: 140, grass: 2, alder: 12 },
  { date: '2026-04-11', birch: 60, grass: 6, alder: 4 },
  { date: '2026-04-12', birch: 9, grass: 12, alder: 0 },
  { date: '2026-04-13', birch: 210, grass: 35, alder: 0 },
]
const pollutantSamples = [
  { key: 'pm2_5', label: 'PM2.5', index: 34, value: 11.8 },
  { key: 'pm10', label: 'PM10', index: 20, value: 14.2 },
  { key: 'no2', label: 'NO₂', index: 15, value: 19.4 },
  { key: 'o3', label: 'O₃', index: 22, value: 41 },
]
const warningSamples = [
  {
    id: 'w1',
    event: 'Wind',
    headline: 'Sturmböen bis 90 km/h',
    severity: 'severe',
    area: 'Zürich',
    onset: '2026-12-20T15:00:00+01:00',
    expires: '2026-12-21T06:00:00+01:00',
    description: 'Es werden Böen von 70 bis 90 km/h erwartet.',
    instruction: 'Lose Gegenstände sichern.',
    source: 'MeteoAlarm',
    url: 'https://meteoalarm.org/',
  },
  { id: 'w2', event: 'Snow', headline: 'Schneefall 10–20 cm', severity: 'moderate', area: 'Graubünden', source: 'MeteoAlarm' },
]
const comparisonSamples = [
  { source: 'open-meteo', name: 'Open-Meteo', points: hourlySamples.map((h) => ({ time: h.time, temperature: h.temperature, precipitation: h.precipitation, windSpeed: h.windSpeed })) },
  {
    source: 'met-norway',
    name: 'MET Norway',
    points: hourlySamples.map((h, i) => ({ time: h.time, temperature: Number((h.temperature + Math.sin(i / 4) * 0.9).toFixed(1)), precipitation: h.precipitation * 0.8, windSpeed: h.windSpeed + 2 })),
  },
]
const locationSamples = [
  { id: 2657896, name: 'Zürich', latitude: 47.37, longitude: 8.55, country: 'Schweiz', countryCode: 'CH', admin1: 'Zürich' },
  { id: 2661604, name: 'Basel', latitude: 47.56, longitude: 7.59, country: 'Schweiz', countryCode: 'CH', admin1: 'Basel-Stadt' },
  { id: 2867714, name: 'München', latitude: 48.14, longitude: 11.58, country: 'Deutschland', countryCode: 'DE', admin1: 'Bayern' },
]
const searchSample = async (q: string) => locationSamples.filter((l) => l.name.toLowerCase().includes(q.toLowerCase()))
const sourceSamples = [
  { id: 'open-meteo', name: 'Open-Meteo', ok: true, attribution: 'Weather data by Open-Meteo.com (CC BY 4.0)', url: 'https://open-meteo.com/', fetchedAt: '2026-12-20T10:30:00Z' },
  { id: 'met-norway', name: 'MET Norway', ok: true, stale: true, error: 'HTTP 503', attribution: 'Data from MET Norway (CC BY 4.0)', url: 'https://api.met.no/' },
  { id: 'meteoalarm', name: 'MeteoAlarm', ok: false, error: 'timeout', attribution: 'Warnings: MeteoAlarm / EUMETNET', url: 'https://meteoalarm.org/' },
]
const interfaceSamples = [
  { name: 'eth0', isUp: true, speedMbps: 1000, mtu: 1500, addresses: [{ family: 'ipv4', address: '192.168.1.10' }, { family: 'mac', address: '3c:52:82:aa:10:01' }], rxRate: 1_250_000, txRate: 180_000, rxBytes: 9.4e9, txBytes: 1.2e9, errorsIn: 0, errorsOut: 0 },
  { name: 'wlan0', isUp: false, addresses: [{ family: 'mac', address: '3c:52:82:aa:10:02' }], rxRate: 0, txRate: 0, rxBytes: 0, txBytes: 0 },
  { name: 'docker0', isUp: true, speedMbps: 10000, addresses: [{ family: 'ipv4', address: '172.17.0.1' }], rxRate: 42_000, txRate: 51_000, rxBytes: 3.1e8, txBytes: 4.4e8, errorsIn: 3 },
]
const throughputSamples = Array.from({ length: 60 }, (_, i) => ({
  time: new Date(H0 + i * 5000).toISOString(),
  rxRate: Math.round(900_000 + Math.sin(i / 5) * 400_000 + (i % 7) * 30_000),
  txRate: Math.round(150_000 + Math.cos(i / 6) * 60_000),
}))
const probeHistory = (base: number, fail = -1) =>
  Array.from({ length: 30 }, (_, i) => ({ time: new Date(H0 + i * 30_000).toISOString(), ok: i !== fail, latencyMs: i === fail ? null : base + ((i * 7) % 9) }))
const probeSamples = [
  { name: 'Cloudflare DNS', host: '1.1.1.1', port: 53, ok: true, latencyMs: 9.8, availability: 1, history: probeHistory(8) },
  { name: 'NAS', host: 'nas.local', port: 445, ok: true, latencyMs: 210, availability: 0.967, history: probeHistory(190, 12) },
  { name: 'Kamera', host: '192.168.1.40', port: 554, ok: false, latencyMs: null, error: 'timeout', availability: 0.4, history: probeHistory(25, 29) },
]
const stateSamples = [
  { state: 'ESTABLISHED', count: 42 },
  { state: 'LISTEN', count: 9 },
  { state: 'TIME_WAIT', count: 14 },
  { state: 'CLOSE_WAIT', count: 2 },
]
const portSamples = [
  { port: 22, protocol: 'tcp', address: '0.0.0.0' },
  { port: 5432, protocol: 'tcp', address: '127.0.0.1' },
  { port: 6379, protocol: 'tcp', address: '127.0.0.1' },
  { port: 8000, protocol: 'tcp', address: '127.0.0.1' },
  { port: 5353, protocol: 'udp', address: '0.0.0.0' },
]
const diskSamples = [
  { mountpoint: '/', device: '/dev/nvme0n1p2', fstype: 'ext4', total: 512e9, used: 301e9, percent: 58.8 },
  { mountpoint: '/var/lib/docker', device: '/dev/sdb1', fstype: 'xfs', total: 1e12, used: 870e9, percent: 87 },
  { mountpoint: '/boot/efi', device: '/dev/nvme0n1p1', fstype: 'vfat', total: 536e6, used: 510e6, percent: 95.1 },
]
const processSamples = [
  { pid: 1342, name: 'postgres', cpuPercent: 6.2, memoryPercent: 3.1, memoryRss: 260e6 },
  { pid: 1580, name: 'uvicorn', cpuPercent: 3.4, memoryPercent: 1.4, memoryRss: 118e6 },
  { pid: 1601, name: 'node (vite)', cpuPercent: 1.1, memoryPercent: 4.6, memoryRss: 380e6 },
  { pid: 990, name: 'redis-server', cpuPercent: 0.4, memoryPercent: 0.3, memoryRss: 21e6 },
  { pid: 1204, name: 'influxd', cpuPercent: 2.6, memoryPercent: 2.2, memoryRss: 184e6 },
]
const datastoreSamples = [
  { key: 'postgres', name: 'PostgreSQL', ok: true, version: '18.1', latencyMs: 1.4, uptimeSeconds: 356_000, details: { size: '48234496', connections: '6/100', tables: '12' } },
  { key: 'redis', name: 'Redis', ok: true, version: '8.2.2', latencyMs: 0.5, uptimeSeconds: 356_100, details: { memory: '2350000', clients: '4', keys: '38', hitRate: '0.962' } },
  { key: 'influx', name: 'InfluxDB', ok: false, details: {} },
]
const countdownSamples = [
  { id: 1, title: 'Wochenende Engadin', kind: 'trip', nextDate: '2026-12-31', daysUntil: 11 },
  { id: 2, title: 'Geburtstag Alex', kind: 'birthday', nextDate: '2027-01-13', daysUntil: 24, years: 35 },
  { id: 3, title: 'Jahrestag', kind: 'anniversary', nextDate: '2027-10-21', daysUntil: 305, years: 7 },
  { id: 4, title: 'Konzert', kind: 'event', nextDate: '2026-12-22', daysUntil: 2 },
]
const moodSamples = Array.from({ length: 14 }, (_, i) => {
  const date = new Date(Date.UTC(2026, 11, 7 + i)).toISOString().slice(0, 10)
  return [
    { partner: 'a', date, mood: [4, 4, 3, 5, 4, 2, 3, 4, 5, 4, 4, 3, 4, 5][i] },
    ...(i % 5 === 4 ? [] : [{ partner: 'b', date, mood: [3, 4, 4, 4, 5, 3, 3, 4, 4, 5, 3, 4, 4, 4][i] }]),
  ]
}).flat()
const expenseSamples = [
  { id: 1, title: 'Wocheneinkauf', amount: 142.35, paidBy: 'a', shareA: 50, date: '2026-12-19', category: 'groceries' },
  { id: 2, title: 'Pizza', amount: 48, paidBy: 'b', shareA: 50, date: '2026-12-17', category: 'dining' },
  { id: 3, title: 'Bahnbillette', amount: 196, paidBy: 'a', shareA: 50, date: '2026-12-15', category: 'travel' },
  { id: 4, title: 'Geschenk Mama Sam', amount: 85, paidBy: 'a', shareA: 0, date: '2026-12-08', category: 'gifts' },
]
const noteSamples = [
  { id: 1, text: 'Pflanzen giessen nicht vergessen, ich bin bis Freitag weg.', author: 'Alex', color: 'green', pinned: true, createdAt: '2026-12-18T08:00:00Z' },
  { id: 2, text: 'Reservation Samstag 19:30 bestätigt.', author: 'Sam', color: 'blue', pinned: false, createdAt: '2026-12-19T12:00:00Z' },
  { id: 3, text: 'Einkauf: Milch, Brot, Basilikum', author: 'Sam', color: 'yellow', pinned: false, createdAt: '2026-12-20T07:30:00Z' },
]
const bucketSamples = [
  { id: 1, title: 'Kochkurs Thai', category: 'experience', cost: 2, done: false },
  { id: 2, title: 'Sonnenaufgang auf dem Uetliberg', category: 'date', cost: 0, done: false },
  { id: 3, title: 'Interrail Skandinavien', category: 'trip', cost: 3, done: false },
  { id: 4, title: 'Fondue-Abend', category: 'food', cost: 1, done: true },
]
const deviceSamples = [
  { id: 1, name: 'Zigbee Koordinator', kind: 'gateway', protocol: 'zigbee', gatewayId: null, room: 'Technik', status: 'online' },
  { id: 2, name: 'Stehlampe', kind: 'actuator', protocol: 'zigbee', gatewayId: 1, room: 'Wohnzimmer', status: 'online' },
  { id: 3, name: 'Wohnzimmer Klima', kind: 'sensor', protocol: 'zigbee', gatewayId: 1, room: 'Wohnzimmer', status: 'updating' },
  { id: 4, name: 'KNX IP Router', kind: 'gateway', protocol: 'knx', gatewayId: null, room: 'Technik', status: 'online' },
  { id: 5, name: 'Raumcontroller Büro', kind: 'controller', protocol: 'knx', gatewayId: 4, room: 'Büro', status: 'online' },
  { id: 6, name: 'Infodisplay Flur', kind: 'viewer', protocol: 'ethernet', gatewayId: null, room: 'Flur', status: 'offline' },
  { id: 7, name: 'Wandpanel Küche', kind: 'viewer', protocol: 'wifi', gatewayId: null, room: 'Küche', status: 'disabled' },
]
const configFieldSamples = [
  { key: 'dashboard', type: 'select', default: 'home', options: ['home', 'weather', 'network', 'system'] },
  { key: 'brightness', type: 'int', default: 70, min: 0, max: 100, unit: '%' },
  { key: 'screen_timeout', type: 'int', default: 300, min: 0, max: 3600, unit: 's' },
  { key: 'kiosk', type: 'bool', default: true },
  { key: 'label', type: 'string', default: 'Küche', maxLength: 24 },
]
const candidateSamples = [
  { id: 'a1b2c3d4', kind: 'sensor', protocol: 'zigbee', manufacturer: 'Aqara', model: 'Temperatur-/Feuchtesensor', address: '0x00158d0009a1b2c3', rssi: -58 },
  { id: 'e5f6a7b8', kind: 'actuator', protocol: 'zigbee', manufacturer: 'IKEA', model: 'Tradfri LED', address: '0x000d6ffffe4d5e6f', rssi: -77 },
]
const permissionSamples = [
  { key: 'dashboards.view', roles: ['admin', 'controller', 'viewer'] },
  { key: 'devices.control', roles: ['admin', 'controller'] },
  { key: 'devices.configure', roles: ['admin'] },
  { key: 'relationship.edit', roles: ['admin', 'controller'] },
  { key: 'users.manage', roles: ['admin'] },
]
const auditSamples = [
  { id: 6, at: '2026-12-20T10:12:00Z', actor: 'admin', action: 'control', level: 'info', message: 'Befehl: on=true, level=80', subject: 'Stehlampe' },
  { id: 5, at: '2026-12-20T09:58:00Z', actor: 'system', action: 'firmware-update', level: 'info', message: 'Firmware 2.3.088 installiert', subject: 'Stehlampe' },
  { id: 4, at: '2026-12-20T09:57:40Z', actor: 'admin', action: 'firmware-update', level: 'warning', message: 'Firmware-Update gestartet', subject: 'Stehlampe' },
  { id: 3, at: '2026-12-19T18:20:00Z', actor: 'carla', action: 'test-connection', level: 'error', message: 'Verbindungstest fehlgeschlagen', subject: 'Infodisplay Flur' },
  { id: 2, at: '2026-12-19T08:00:00Z', actor: 'admin', action: 'pairing', level: 'info', message: 'Gerät Bewegungsmelder angelernt', subject: 'Zigbee Koordinator' },
]
const seriesSamples = [
  { name: 'Indoor', values: hourlySamples.map((h) => Number((21 + h.temperature / 4).toFixed(1))), color: 'primary', type: 'line' },
  { name: 'Outdoor', values: hourlySamples.map((h) => h.temperature), color: 'warning', type: 'area' },
  { name: 'Rain', values: hourlySamples.map((h) => h.precipitation), color: 'info', type: 'bar', axis: 'right' },
]


// -----------------------------------------------------------------------------
// Sample data: git-backed documents
// -----------------------------------------------------------------------------
const markdownSample = `# Heizung Wartung

Termin mit **Muster Haustechnik** am _Dienstag_.

## Offen

- [x] Termin vereinbaren
- [ ] Filter bestellen
- [ ] Rechnung ablegen

> Nächste Wartung im Oktober.

| Teil | Preis |
|---|---|
| Filter | CHF 38.– |

Dokumentation: [Hersteller](https://example.org) · \`ventil-3\``
const markdownBefore = markdownSample.replace('- [ ] Filter bestellen\n', '').replace('Oktober', 'September')
const fileSamples = [
  { path: 'willkommen.md', title: 'Willkommen', pinned: true },
  { path: 'projekte/heizung-wartung.md', title: 'Heizung Wartung' },
  { path: 'projekte/garten/hochbeet.md', title: 'Hochbeet' },
  { path: 'rezepte/zopf.md', title: 'Zopf' },
  { path: 'rezepte/fondue.md', title: 'Fondue' },
]
const commitSamples = [
  { sha: '3f2a9c1d7e5b4a6c8d0e1f2a3b4c5d6e7f8a9b0c', author: 'Alex', date: '2026-12-20T09:41:00Z', message: 'Notiz geändert: Heizung Wartung' },
  { sha: '8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d3e2f1a0b9c', author: 'Sam', date: '2026-12-18T17:02:00Z', message: 'Notiz geändert: Heizung Wartung' },
  { sha: 'c0ffee00c0ffee00c0ffee00c0ffee00c0ffee00', author: 'Alex', date: '2026-12-12T07:15:00Z', message: 'Notiz erstellt: Heizung Wartung' },
]
const repoStatusSample = {
  key: 'notes', title: 'Notizen', remote: 'https://github.com/me/notes.git', branch: 'main', head: '3f2a9c1',
  ahead: 1, behind: 0, lastSyncAt: '2026-12-20T09:30:00Z', lastError: null, files: 14,
}
const taskSamples = [
  { id: 'a1', text: 'Steuererklärung einreichen', done: false, priority: 'high', due: '2026-12-10', tags: ['admin'] },
  { id: 'b2', text: 'Velo-Service', done: false, priority: 'medium', due: '2026-12-27', tags: ['velo'] },
  { id: 'c3', text: 'Basilikum', done: false, priority: 'low', tags: ['einkauf'] },
  { id: 'd4', text: 'Fenster putzen', done: true },
]
const ledgerSamples = [
  { id: 'l1', date: '2026-12-01', description: 'Lohn', category: 'Einkommen', amount: 6200, kind: 'income', account: 'Konto' },
  { id: 'l2', date: '2026-12-01', description: 'Miete', category: 'Wohnen', amount: 1850, kind: 'expense', account: 'Konto' },
  { id: 'l3', date: '2026-12-03', description: 'Wocheneinkauf', category: 'Lebensmittel', amount: 142.35, kind: 'expense', account: 'Karte' },
  { id: 'l4', date: '2026-12-05', description: 'Halbtax', category: 'Mobilität', amount: 190, kind: 'expense', account: 'Karte' },
  { id: 'l5', date: '2026-12-07', description: 'Pizza', category: 'Restaurant', amount: 48, kind: 'expense', account: 'Twint' },
]
const categorySamples = [
  { category: 'Wohnen', amount: 1850, share: 0.83 },
  { category: 'Mobilität', amount: 190, share: 0.085 },
  { category: 'Lebensmittel', amount: 142.35, share: 0.064 },
  { category: 'Restaurant', amount: 48, share: 0.021 },
]

const defs: Def[] = [
  {
    name: 'WeatherCard',
    component: WeatherCard,
    defaults: { condition: 'partlycloudy', hours: 12, days: 7, compact: false },
    fixed: { weather: weatherSample },
    nested: ['condition'],
    compose: ({ condition, ...rest }, fixed) => ({ ...rest, weather: { ...(fixed.weather as object), condition } }),
    controls: [
      {
        key: 'condition',
        type: 'select',
        options: ['sunny', 'clear-night', 'partlycloudy', 'cloudy', 'rainy', 'pouring', 'lightning-rainy', 'snowy', 'snowy-rainy', 'hail', 'fog', 'windy', 'exceptional'],
      },
      { key: 'hours', type: 'slider', min: 0, max: 12, step: 1 },
      { key: 'days', type: 'slider', min: 0, max: 7, step: 1 },
      { key: 'compact', type: 'boolean' },
    ],
  },
  {
    name: 'PlannerCalendar',
    component: PlannerCalendar,
    defaults: { view: 'month', weekStart: 1, maxItemsPerDay: 3, showTodos: true, readonly: false, loading: false, height: 560, dayStartHour: 7, dayEndHour: 22, agendaDays: 14 },
    fixed: { events: plannerEvents, todos: plannerTodos },
    model: now,
    controls: [
      { key: 'view', type: 'select', options: ['month', 'week', 'day', 'agenda'] },
      { key: 'weekStart', type: 'select', options: [1, 0] },
      { key: 'maxItemsPerDay', type: 'number', min: 1, max: 8 },
      { key: 'showTodos', type: 'boolean' },
      { key: 'readonly', type: 'boolean' },
      { key: 'loading', type: 'boolean' },
      { key: 'height', type: 'slider', min: 360, max: 900, step: 20 },
      { key: 'dayStartHour', type: 'number', min: 0, max: 12 },
      { key: 'dayEndHour', type: 'number', min: 13, max: 24 },
      { key: 'agendaDays', type: 'number', min: 1, max: 60 },
    ],
  },
  {
    name: 'PlannerMonth',
    component: PlannerMonth,
    defaults: { weekStart: 1, maxItemsPerDay: 3, showTodos: true, readonly: false, height: 520 },
    fixed: { events: plannerEvents, todos: plannerTodos, focus: now },
    controls: [
      { key: 'weekStart', type: 'select', options: [1, 0] },
      { key: 'maxItemsPerDay', type: 'number', min: 1, max: 8 },
      { key: 'showTodos', type: 'boolean' },
      { key: 'readonly', type: 'boolean' },
      { key: 'height', type: 'slider', min: 320, max: 900, step: 20 },
    ],
  },
  {
    name: 'PlannerTimeGrid',
    component: PlannerTimeGrid,
    defaults: { days: 7, dayStartHour: 7, dayEndHour: 22, snapMinutes: 30, showTodos: true, readonly: false, height: 520 },
    fixed: { events: plannerEvents, todos: plannerTodos, start: at(-((now.getDay() + 6) % 7)) },
    controls: [
      { key: 'days', type: 'number', min: 1, max: 7 },
      { key: 'dayStartHour', type: 'number', min: 0, max: 12 },
      { key: 'dayEndHour', type: 'number', min: 13, max: 24 },
      { key: 'snapMinutes', type: 'select', options: [15, 30, 60] },
      { key: 'showTodos', type: 'boolean' },
      { key: 'readonly', type: 'boolean' },
      { key: 'height', type: 'slider', min: 320, max: 900, step: 20 },
    ],
  },
  {
    name: 'PlannerAgenda',
    component: PlannerAgenda,
    defaults: { days: 14, showTodos: true, readonly: false, height: 480 },
    fixed: { events: plannerEvents, todos: plannerTodos, start: at(-3) },
    controls: [
      { key: 'days', type: 'number', min: 1, max: 60 },
      { key: 'showTodos', type: 'boolean' },
      { key: 'readonly', type: 'boolean' },
      { key: 'height', type: 'slider', min: 0, max: 900, step: 20 },
    ],
  },
  {
    name: 'MiniCalendar',
    component: MiniCalendar,
    defaults: { weekStart: 1 },
    fixed: { eventDays: [...new Set(plannerEvents.map((e) => e.start.slice(0, 10)))], todoDays: plannerTodos.filter((t) => !t.done).map((t) => t.due) },
    model: now,
    controls: [{ key: 'weekStart', type: 'select', options: [1, 0] }],
  },
  {
    name: 'EventEditor',
    component: EventEditor,
    defaults: { busy: false, readonly: false, canDelete: true },
    model: plannerDraft,
    controls: [
      { key: 'busy', type: 'boolean' },
      { key: 'readonly', type: 'boolean' },
      { key: 'canDelete', type: 'boolean' },
    ],
  },
  {
    name: 'RecurrencePicker',
    component: RecurrencePicker,
    defaults: { startDate: isoDay(0), disabled: false },
    model: { freq: 'weekly', interval: 1, until: null, count: null, weekdays: ['MO', 'WE'] },
    controls: [
      { key: 'startDate', type: 'text' },
      { key: 'disabled', type: 'boolean' },
    ],
  },
  {
    name: 'EventCard',
    component: EventCard,
    defaults: { canEdit: true, recurrence: 'wöchentlich am Mo, Mi', sourceName: 'Termine' },
    fixed: { event: { ...plannerEvents[0], description: 'Agenda im Wiki, Protokoll rotierend.', location: 'Sitzungszimmer 2' } },
    controls: [
      { key: 'canEdit', type: 'boolean' },
      { key: 'recurrence', type: 'text' },
      { key: 'sourceName', type: 'text' },
    ],
  },
  {
    name: 'DueTodoList',
    component: DueTodoList,
    defaults: { readonly: false, maxUpcoming: 8, showDone: false },
    fixed: { todos: plannerTodos },
    controls: [
      { key: 'readonly', type: 'boolean' },
      { key: 'maxUpcoming', type: 'number', min: 1, max: 20 },
      { key: 'showDone', type: 'boolean' },
    ],
  },
  {
    name: 'TodoQuickAdd',
    component: TodoQuickAdd,
    defaults: { due: isoDay(0), busy: false, disabled: false },
    fixed: { lists: [{ value: 'haushalt', title: 'Haushalt' }, { value: 'privat', title: 'Privat' }] },
    controls: [
      { key: 'due', type: 'text' },
      { key: 'busy', type: 'boolean' },
      { key: 'disabled', type: 'boolean' },
    ],
  },
  {
    name: 'CalendarView',
    component: CalendarView,
    defaults: { view: 'month', weekStart: 1, maxEventsPerDay: 3, height: 520, dayStartHour: 7, dayEndHour: 21 },
    fixed: { events: calendarEvents },
    controls: [
      { key: 'view', type: 'select', options: ['month', 'week', 'agenda'] },
      { key: 'weekStart', type: 'select', options: [1, 0] },
      { key: 'maxEventsPerDay', type: 'number', min: 1, max: 6 },
      { key: 'height', type: 'slider', min: 320, max: 800, step: 20 },
      { key: 'dayStartHour', type: 'number', min: 0, max: 12 },
      { key: 'dayEndHour', type: 'number', min: 13, max: 24 },
    ],
  },
  {
    name: 'TodoList',
    component: TodoList,
    defaults: { title: 'Haushalt', readonly: false, loading: false },
    fixed: { items: todoItems },
    controls: [
      { key: 'title', type: 'text' },
      { key: 'readonly', type: 'boolean' },
      { key: 'loading', type: 'boolean' },
    ],
  },
  {
    name: 'PlantCard',
    component: PlantCard,
    defaults: { health: 'thirsty', moisture: 14, daysUntilWatering: -1, light: 'bright', readonly: false, busy: false },
    fixed: { plant: { name: 'Monstera', species: 'Monstera deliciosa', location: 'Wohnzimmer', moistureMin: 25, moistureMax: 60, wateringIntervalDays: 7 } },
    nested: ['health', 'moisture', 'daysUntilWatering', 'light'],
    compose: ({ health, moisture, daysUntilWatering, light, ...rest }, fixed) => ({
      ...rest,
      plant: { ...(fixed.plant as object), health, light, daysUntilWatering, sensor: { moisture } },
    }),
    controls: [
      { key: 'health', type: 'select', options: ['ok', 'thirsty', 'overwatered', 'needs_fertilizer', 'unknown'] },
      { key: 'moisture', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'daysUntilWatering', type: 'slider', min: -5, max: 7, step: 1 },
      { key: 'light', type: 'select', options: ['low', 'medium', 'bright', 'direct'] },
      { key: 'readonly', type: 'boolean' },
      { key: 'busy', type: 'boolean' },
    ],
    simulate: { key: 'moisture', min: 0, max: 100, step: 6 },
  },
  {
    name: 'RadialGauge',
    component: RadialGauge,
    defaults: { value: 42, min: 0, max: 100, unit: 'kW', label: 'Power', decimals: 1, color: 'primary', size: 220, showTicks: true, majorTicks: 6 },
    fixed: { zones: zonesDefault },
    controls: [
      { key: 'value', type: 'slider', min: 0, max: 100, step: 0.5 },
      { key: 'unit', type: 'text' },
      { key: 'label', type: 'text' },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
      { key: 'color', type: 'select', options: ['primary', 'secondary', 'success', 'warning', 'error', 'info'] },
      { key: 'size', type: 'slider', min: 120, max: 320, step: 10 },
      { key: 'majorTicks', type: 'number', min: 2, max: 11 },
      { key: 'showTicks', type: 'boolean' },
    ],
    simulate: { key: 'value', min: 0, max: 100, step: 6 },
  },
  {
    name: 'DigitalDigit',
    component: DigitalDigit,
    defaults: { value: 1234.5, digits: 7, decimals: 1, color: 'on-surface', background: 'transparent', height: 48, showInactive: false, unit: 'kWh' },
    controls: [
      { key: 'value', type: 'number', step: 0.1 },
      { key: 'digits', type: 'number', min: 1, max: 12 },
      { key: 'decimals', type: 'number', min: 0, max: 4 },
      { key: 'color', type: 'select', options: ['on-surface', 'primary', 'success', 'warning', 'error'] },
      { key: 'background', type: 'select', options: ['transparent', '#111111', '#f5f5f5'] },
      { key: 'height', type: 'slider', min: 24, max: 120, step: 4 },
      { key: 'showInactive', type: 'boolean' },
      { key: 'unit', type: 'text' },
    ],
    simulate: { key: 'value', min: 0, max: 99999, step: 37.3 },
  },
  {
    name: 'StateOfCharge',
    component: StateOfCharge,
    defaults: { value: 68, charging: true, power: 3.4, orientation: 'horizontal', size: 180, low: 20, critical: 10, showLabel: true },
    controls: [
      { key: 'value', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'charging', type: 'boolean' },
      { key: 'power', type: 'number', step: 0.1 },
      { key: 'orientation', type: 'select', options: ['horizontal', 'vertical'] },
      { key: 'size', type: 'slider', min: 80, max: 300, step: 10 },
      { key: 'low', type: 'number', min: 0, max: 100 },
      { key: 'critical', type: 'number', min: 0, max: 100 },
      { key: 'showLabel', type: 'boolean' },
    ],
    simulate: { key: 'value', min: 0, max: 100, step: 4 },
  },
  {
    name: 'LinearGauge',
    component: LinearGauge,
    defaults: { value: 3.8, min: 0, max: 6, target: 4, unit: 'bar', label: 'Pressure', decimals: 2, orientation: 'horizontal', length: 300, thickness: 18, ticks: 7 },
    fixed: { zones: [{ from: 5, to: 6, color: 'error' }, { from: 0, to: 1, color: 'warning' }] },
    controls: [
      { key: 'value', type: 'slider', min: 0, max: 6, step: 0.05 },
      { key: 'target', type: 'number', step: 0.1 },
      { key: 'unit', type: 'text' },
      { key: 'label', type: 'text' },
      { key: 'orientation', type: 'select', options: ['horizontal', 'vertical'] },
      { key: 'length', type: 'slider', min: 120, max: 500, step: 10 },
      { key: 'thickness', type: 'slider', min: 6, max: 40, step: 2 },
      { key: 'ticks', type: 'number', min: 2, max: 13 },
    ],
    simulate: { key: 'value', min: 0, max: 6, step: 0.3 },
  },
  {
    name: 'TankLevel',
    component: TankLevel,
    defaults: { value: 64, capacity: 5000, unit: 'L', label: 'Tank T-01', color: 'info', highAlarm: 90, lowAlarm: 10, width: 160, height: 220, animated: true },
    controls: [
      { key: 'value', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'capacity', type: 'number', min: 0 },
      { key: 'unit', type: 'text' },
      { key: 'label', type: 'text' },
      { key: 'color', type: 'select', options: ['info', 'primary', 'secondary', 'success', 'warning'] },
      { key: 'highAlarm', type: 'number', min: 0, max: 100 },
      { key: 'lowAlarm', type: 'number', min: 0, max: 100 },
      { key: 'animated', type: 'boolean' },
    ],
    simulate: { key: 'value', min: 0, max: 100, step: 5 },
  },
  {
    name: 'ThermometerGauge',
    component: ThermometerGauge,
    defaults: { value: 21.5, min: -20, max: 60, unit: '°C', label: 'Outdoor', decimals: 1, trackExtremes: true, height: 240 },
    controls: [
      { key: 'value', type: 'slider', min: -20, max: 60, step: 0.5 },
      { key: 'unit', type: 'text' },
      { key: 'label', type: 'text' },
      { key: 'decimals', type: 'number', min: 0, max: 2 },
      { key: 'trackExtremes', type: 'boolean' },
      { key: 'height', type: 'slider', min: 120, max: 360, step: 10 },
    ],
    simulate: { key: 'value', min: -20, max: 60, step: 3 },
  },
  {
    name: 'StatusLed',
    component: StatusLed,
    defaults: { state: 'ok', blink: false, size: 20, label: 'Pump P-101' },
    controls: [
      { key: 'state', type: 'select', options: ['ok', 'warning', 'error', 'info', 'off'] },
      { key: 'blink', type: 'select', options: [false, 'slow', 'fast'] },
      { key: 'size', type: 'slider', min: 8, max: 48, step: 2 },
      { key: 'label', type: 'text' },
    ],
  },
  {
    name: 'StackLight',
    component: StackLight,
    defaults: { size: 56, label: 'Line 1' },
    fixed: {
      layers: [
        { color: '#e53935', state: 'blink', label: 'Fault' },
        { color: '#fdd835', state: 'off', label: 'Warning' },
        { color: '#43a047', state: 'on', label: 'Running' },
        { color: '#1e88e5', state: 'off', label: 'Material request' },
      ],
    },
    controls: [
      { key: 'size', type: 'slider', min: 24, max: 120, step: 4 },
      { key: 'label', type: 'text' },
    ],
  },
  {
    name: 'RotaryKnob',
    component: RotaryKnob,
    model: 40,
    defaults: { min: 0, max: 100, step: 1, size: 140, label: 'Setpoint', unit: '%', decimals: 0, color: 'primary', disabled: false },
    controls: [
      { key: 'min', type: 'number' },
      { key: 'max', type: 'number' },
      { key: 'step', type: 'number', min: 0.1, step: 0.1 },
      { key: 'size', type: 'slider', min: 60, max: 240, step: 10 },
      { key: 'label', type: 'text' },
      { key: 'unit', type: 'text' },
      { key: 'color', type: 'select', options: ['primary', 'secondary', 'success', 'warning', 'error'] },
      { key: 'disabled', type: 'boolean' },
    ],
  },
  {
    name: 'RealtimeTrend',
    component: RealtimeTrend,
    defaults: { capacity: 60, unit: '°C', height: 220, decimals: 1, showLegend: true },
    fixed: { series: trendSeries },
    controls: [
      { key: 'capacity', type: 'slider', min: 10, max: 60, step: 5 },
      { key: 'unit', type: 'text' },
      { key: 'height', type: 'slider', min: 100, max: 400, step: 10 },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
      { key: 'showLegend', type: 'boolean' },
    ],
  },
  {
    name: 'EnergyFlow',
    component: EnergyFlow,
    defaults: { pv: 7.2, grid: -1.4, battery: 2.3, load: 3.5, soc: 72, size: 320 },
    controls: [
      { key: 'pv', type: 'slider', min: 0, max: 15, step: 0.1 },
      { key: 'grid', type: 'slider', min: -10, max: 10, step: 0.1 },
      { key: 'battery', type: 'slider', min: -5, max: 5, step: 0.1 },
      { key: 'load', type: 'slider', min: 0, max: 15, step: 0.1 },
      { key: 'soc', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'size', type: 'slider', min: 200, max: 480, step: 10 },
    ],
  },
  {
    name: 'MatrixHeatmap',
    component: MatrixHeatmap,
    defaults: { colorScale: 'viridis', showValues: true, decimals: 2, unit: 'V', cellSize: 40, gap: 2 },
    fixed: { data: heatmapData },
    controls: [
      { key: 'colorScale', type: 'select', options: ['viridis', 'blue-red', 'green-red'] },
      { key: 'showValues', type: 'boolean' },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
      { key: 'unit', type: 'text' },
      { key: 'cellSize', type: 'slider', min: 16, max: 64, step: 2 },
      { key: 'gap', type: 'slider', min: 0, max: 8, step: 1 },
    ],
  },
  {
    name: 'ProcessSymbol',
    component: ProcessSymbol,
    defaults: { kind: 'pump', active: true, fault: false, size: 160, label: 'P-101', showPipes: true },
    controls: [
      { key: 'kind', type: 'select', options: ['pump', 'valve'] },
      { key: 'active', type: 'boolean' },
      { key: 'fault', type: 'boolean' },
      { key: 'size', type: 'slider', min: 80, max: 320, step: 10 },
      { key: 'label', type: 'text' },
      { key: 'showPipes', type: 'boolean' },
    ],
  },
  {
    name: 'CircularRangeSlider',
    component: CircularRangeSlider,
    model: [6, 18],
    defaults: { min: 0, max: 24, step: 0.5, minRange: 1, size: 260, color: 'primary', label: 'Operating hours', ticks: 9, disabled: false },
    fixed: { formatValue: hourFormat },
    controls: [
      { key: 'step', type: 'select', options: [0.5, 1, 2] },
      { key: 'minRange', type: 'number', min: 0, max: 12 },
      { key: 'size', type: 'slider', min: 160, max: 360, step: 10 },
      { key: 'color', type: 'select', options: ['primary', 'secondary', 'success', 'warning', 'error'] },
      { key: 'label', type: 'text' },
      { key: 'disabled', type: 'boolean' },
    ],
  },
  {
    name: 'SankeyDiagram',
    component: SankeyDiagram,
    defaults: { height: 340, nodeWidth: 14, nodePadding: 18, unit: 'kWh', decimals: 1 },
    fixed: { nodes: sankeyNodes, links: sankeyLinks },
    controls: [
      { key: 'height', type: 'slider', min: 200, max: 600, step: 20 },
      { key: 'nodeWidth', type: 'slider', min: 4, max: 40, step: 2 },
      { key: 'nodePadding', type: 'slider', min: 4, max: 60, step: 2 },
      { key: 'unit', type: 'text' },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
    ],
  },
  {
    name: 'NetworkGraph',
    component: NetworkGraph,
    defaults: { height: 420, linkDistance: 70, charge: -220, showLabels: true },
    fixed: { nodes: networkNodes, links: networkLinks },
    controls: [
      { key: 'height', type: 'slider', min: 240, max: 640, step: 20 },
      { key: 'linkDistance', type: 'slider', min: 20, max: 200, step: 5 },
      { key: 'charge', type: 'slider', min: -600, max: -20, step: 10 },
      { key: 'showLabels', type: 'boolean' },
    ],
  },
  {
    name: 'CodeStudio',
    component: CodeStudio,
    defaults: { initialType: 'qrcode', initialText: 'https://example.com' },
    controls: [
      { key: 'initialType', type: 'select', options: ['qrcode', 'datamatrix', 'azteccode', 'pdf417', 'code128', 'ean13'] },
      { key: 'initialText', type: 'text' },
    ],
  },
  {
    name: 'ActivityGrid',
    component: ActivityGrid,
    defaults: { levels: 5, color: 'success', cellSize: 13, gap: 3, weekStart: 1, unit: 'deployments' },
    fixed: { data: activityData },
    controls: [
      { key: 'levels', type: 'number', min: 2, max: 9 },
      { key: 'color', type: 'select', options: ['success', 'primary', 'secondary', 'warning', 'error'] },
      { key: 'cellSize', type: 'slider', min: 8, max: 24, step: 1 },
      { key: 'gap', type: 'slider', min: 0, max: 6, step: 1 },
      { key: 'weekStart', type: 'select', options: [1, 0] },
      { key: 'unit', type: 'text' },
    ],
  },
  // ---------------------------------------------------------------------------
  // Operations
  // ---------------------------------------------------------------------------
  {
    name: 'KpiTile',
    component: KpiTile,
    defaults: { label: 'PV yield today', value: 42.6, previous: 38.1, unit: 'kWh', decimals: 1, deltaMode: 'percent', higherIsBetter: true, status: 'ok' },
    fixed: { trend: kpiTrend },
    controls: [
      { key: 'label', type: 'text' },
      { key: 'value', type: 'slider', min: 0, max: 80, step: 0.1 },
      { key: 'previous', type: 'number', step: 0.1 },
      { key: 'unit', type: 'text' },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
      { key: 'deltaMode', type: 'select', options: ['percent', 'absolute'] },
      { key: 'higherIsBetter', type: 'boolean' },
      { key: 'status', type: 'select', options: ['ok', 'warning', 'error'] },
    ],
    simulate: { key: 'value', min: 0, max: 80, step: 3 },
  },
  {
    name: 'Sparkline',
    component: Sparkline,
    defaults: { width: 200, height: 40, color: 'primary', area: true, showLast: true, label: 'Load' },
    fixed: { values: kpiTrend },
    controls: [
      { key: 'width', type: 'slider', min: 60, max: 400, step: 10 },
      { key: 'height', type: 'slider', min: 16, max: 120, step: 4 },
      { key: 'color', type: 'select', options: ['primary', 'success', 'warning', 'error', 'info'] },
      { key: 'area', type: 'boolean' },
      { key: 'showLast', type: 'boolean' },
    ],
  },
  {
    name: 'AlarmList',
    component: AlarmList,
    defaults: { readonly: false, maxItems: 10 },
    fixed: { alarms: alarmSamples },
    controls: [
      { key: 'readonly', type: 'boolean' },
      { key: 'maxItems', type: 'number', min: 1, max: 50 },
    ],
  },
  {
    name: 'StatusHistoryBar',
    component: StatusHistoryBar,
    defaults: { label: 'Gateway GW-01', height: 28, startLabel: '24 h ago', endLabel: 'now', availabilityLabel: 'Availability' },
    fixed: { buckets: historyBuckets },
    controls: [
      { key: 'label', type: 'text' },
      { key: 'height', type: 'slider', min: 8, max: 60, step: 2 },
      { key: 'startLabel', type: 'text' },
      { key: 'endLabel', type: 'text' },
    ],
  },
  {
    name: 'SetpointControl',
    component: SetpointControl,
    model: 55,
    defaults: { actual: 52.3, min: 0, max: 100, step: 0.5, unit: '%', decimals: 1, label: 'Pump P-101 speed', confirm: true, disabled: false },
    controls: [
      { key: 'actual', type: 'slider', min: 0, max: 100, step: 0.1 },
      { key: 'step', type: 'select', options: [0.1, 0.5, 1, 5] },
      { key: 'unit', type: 'text' },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
      { key: 'label', type: 'text' },
      { key: 'confirm', type: 'boolean' },
      { key: 'disabled', type: 'boolean' },
    ],
    simulate: { key: 'actual', min: 0, max: 100, step: 1.5 },
  },
  {
    name: 'FreshnessIndicator',
    component: FreshnessIndicator,
    defaults: { ageSeconds: 4, staleAfter: 10, offlineAfter: 60 },
    nested: ['ageSeconds'],
    compose: ({ ageSeconds, ...rest }) => ({ ...rest, timestamp: Date.now() - Number(ageSeconds) * 1000 }),
    controls: [
      { key: 'ageSeconds', type: 'slider', min: 0, max: 300, step: 1 },
      { key: 'staleAfter', type: 'number', min: 1, max: 120 },
      { key: 'offlineAfter', type: 'number', min: 10, max: 600 },
    ],
  },
  {
    name: 'PropertyList',
    component: PropertyList,
    defaults: { columns: 1, decimals: 2 },
    fixed: { items: deviceProperties },
    controls: [
      { key: 'columns', type: 'select', options: [1, 2] },
      { key: 'decimals', type: 'number', min: 0, max: 4 },
    ],
  },
  {
    name: 'LogViewer',
    component: LogViewer,
    defaults: { height: 240, follow: true },
    fixed: { entries: logSamples },
    controls: [
      { key: 'height', type: 'slider', min: 120, max: 480, step: 20 },
      { key: 'follow', type: 'boolean' },
    ],
  },
  // ---------------------------------------------------------------------------
  // Home (additional)
  // ---------------------------------------------------------------------------
  {
    name: 'ThermostatControl',
    component: ThermostatControl,
    model: 21,
    defaults: { name: 'Wohnzimmer', mode: 'heat', currentTemperature: 20.4, humidity: 46, action: 'heating', step: 0.5, disabled: false },
    controls: [
      { key: 'name', type: 'text' },
      { key: 'mode', type: 'select', options: ['heat', 'cool', 'auto', 'off'] },
      { key: 'currentTemperature', type: 'slider', min: 10, max: 30, step: 0.1 },
      { key: 'humidity', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'action', type: 'select', options: ['heating', 'cooling', 'idle', 'off'] },
      { key: 'step', type: 'select', options: [0.1, 0.5, 1] },
      { key: 'disabled', type: 'boolean' },
    ],
  },
  {
    name: 'EntityTile',
    component: EntityTile,
    model: true,
    defaults: { name: 'Ceiling light', icon: 'mdi-ceiling-light', brightness: 70, subtitle: 'Living room', unavailable: false, readonly: false },
    controls: [
      { key: 'name', type: 'text' },
      { key: 'icon', type: 'select', options: ['mdi-ceiling-light', 'mdi-lightbulb', 'mdi-power-socket-eu', 'mdi-fan', 'mdi-blinds'] },
      { key: 'brightness', type: 'slider', min: 1, max: 100, step: 1 },
      { key: 'subtitle', type: 'text' },
      { key: 'unavailable', type: 'boolean' },
      { key: 'readonly', type: 'boolean' },
    ],
  },
  {
    name: 'AirQualityCard',
    component: AirQualityCard,
    defaults: { room: 'Office', co2: 1180, humidity: 37, temperature: 22.4, pm25: 9 },
    controls: [
      { key: 'room', type: 'text' },
      { key: 'co2', type: 'slider', min: 400, max: 2500, step: 10 },
      { key: 'humidity', type: 'slider', min: 10, max: 90, step: 1 },
      { key: 'temperature', type: 'slider', min: 12, max: 32, step: 0.1 },
      { key: 'pm25', type: 'slider', min: 0, max: 80, step: 1 },
    ],
    simulate: { key: 'co2', min: 400, max: 2500, step: 120 },
  },
  {
    name: 'WindCompass',
    component: WindCompass,
    defaults: { bearing: 240, speed: 14, gust: 31, unit: 'km/h', size: 180 },
    controls: [
      { key: 'bearing', type: 'slider', min: 0, max: 359, step: 1 },
      { key: 'speed', type: 'slider', min: 0, max: 120, step: 1 },
      { key: 'gust', type: 'slider', min: 0, max: 150, step: 1 },
      { key: 'unit', type: 'select', options: ['km/h', 'm/s', 'kn'] },
      { key: 'size', type: 'slider', min: 100, max: 300, step: 10 },
    ],
    simulate: { key: 'bearing', min: 0, max: 359, step: 25 },
  },
  {
    name: 'WasteSchedule',
    component: WasteSchedule,
    defaults: { days: 14 },
    fixed: { pickups: wasteSamples },
    controls: [{ key: 'days', type: 'slider', min: 1, max: 31, step: 1 }],
  },
  {
    name: 'PriceForecast',
    component: PriceForecast,
    defaults: { unit: 'Rp./kWh', decimals: 1, windowHours: 3, height: 140 },
    fixed: { prices: priceSamples },
    controls: [
      { key: 'unit', type: 'text' },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
      { key: 'windowHours', type: 'slider', min: 1, max: 8, step: 1 },
      { key: 'height', type: 'slider', min: 80, max: 260, step: 10 },
    ],
  },
  {
    name: 'PresenceList',
    component: PresenceList,
    defaults: {},
    fixed: { persons: presenceSamples },
    controls: [],
  },

  // ---------------------------------------------------------------------------
  // Operations (chart primitive)
  // ---------------------------------------------------------------------------
  {
    name: 'TimeSeriesChart',
    component: TimeSeriesChart,
    defaults: { height: 220, unit: '°C', rightUnit: 'mm', timeFormat: 'hour', decimals: 1 },
    fixed: { times: hourlySamples.map((h) => h.time), series: seriesSamples },
    controls: [
      { key: 'height', type: 'slider', min: 120, max: 400, step: 10 },
      { key: 'unit', type: 'text' },
      { key: 'rightUnit', type: 'text' },
      { key: 'timeFormat', type: 'select', options: ['hour', 'time', 'day', 'datetime'] },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
    ],
  },
  // ---------------------------------------------------------------------------
  // Weather
  // ---------------------------------------------------------------------------
  {
    name: 'WeatherNow',
    component: WeatherNow,
    defaults: { condition: 'rainy', temperature: 3.4, apparentTemperature: 0.2, humidity: 81, windSpeed: 11, location: 'Zürich' },
    nested: ['condition', 'temperature', 'apparentTemperature', 'humidity', 'windSpeed'],
    compose: ({ condition, temperature, apparentTemperature, humidity, windSpeed, ...rest }) => ({
      ...rest,
      data: { condition, temperature, apparentTemperature, humidity, windSpeed, windGusts: Number(windSpeed) * 2.4, dewPoint: 0.5, pressure: 1012, cloudCover: 96, visibility: 14000, precipitation: 0.1, uvIndex: 0.4 },
    }),
    controls: [
      { key: 'condition', type: 'select', options: ['sunny', 'partlycloudy', 'cloudy', 'rainy', 'pouring', 'snowy', 'fog', 'lightning-rainy', 'clear-night'] },
      { key: 'temperature', type: 'slider', min: -20, max: 40, step: 0.1 },
      { key: 'apparentTemperature', type: 'slider', min: -25, max: 45, step: 0.1 },
      { key: 'humidity', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'windSpeed', type: 'slider', min: 0, max: 120, step: 1 },
      { key: 'location', type: 'text' },
    ],
    simulate: { key: 'temperature', min: -5, max: 15, step: 0.6 },
  },
  {
    name: 'HourlyForecast',
    component: HourlyForecast,
    defaults: { probabilityThreshold: 10, temperatureUnit: '°' },
    fixed: { hours: hourlySamples.slice(0, 24) },
    controls: [
      { key: 'probabilityThreshold', type: 'slider', min: 0, max: 100, step: 5 },
      { key: 'temperatureUnit', type: 'select', options: ['°', '°C', '°F'] },
    ],
  },
  {
    name: 'TemperatureChart',
    component: TemperatureChart,
    defaults: { height: 200, showApparent: true, unit: '°C' },
    fixed: { hours: hourlySamples },
    controls: [
      { key: 'height', type: 'slider', min: 120, max: 400, step: 10 },
      { key: 'showApparent', type: 'boolean' },
      { key: 'unit', type: 'select', options: ['°C', '°F'] },
    ],
  },
  {
    name: 'PrecipitationChart',
    component: PrecipitationChart,
    defaults: { height: 180 },
    fixed: { hours: hourlySamples },
    controls: [{ key: 'height', type: 'slider', min: 120, max: 400, step: 10 }],
  },
  {
    name: 'DailyForecast',
    component: DailyForecast,
    defaults: { todayLabel: 'Today', temperatureUnit: '°' },
    fixed: { days: dailySamples },
    controls: [
      { key: 'todayLabel', type: 'text' },
      { key: 'temperatureUnit', type: 'select', options: ['°', '°C'] },
    ],
  },
  {
    name: 'AirQualityIndex',
    component: AirQualityIndex,
    defaults: { index: 34, title: 'European AQI' },
    fixed: { pollutants: pollutantSamples },
    controls: [
      { key: 'index', type: 'slider', min: 0, max: 120, step: 1 },
      { key: 'title', type: 'text' },
    ],
    simulate: { key: 'index', min: 0, max: 120, step: 8 },
  },
  {
    name: 'PollenForecast',
    component: PollenForecast,
    defaults: { hideEmpty: true },
    fixed: { days: pollenSamples },
    controls: [{ key: 'hideEmpty', type: 'boolean' }],
  },
  {
    name: 'UvIndexMeter',
    component: UvIndexMeter,
    defaults: { value: 5.2, max: 7.4 },
    controls: [
      { key: 'value', type: 'slider', min: 0, max: 13, step: 0.1 },
      { key: 'max', type: 'slider', min: 0, max: 13, step: 0.1 },
    ],
    simulate: { key: 'value', min: 0, max: 12, step: 0.8 },
  },
  {
    name: 'SunTimes',
    component: SunTimes,
    defaults: { hour: 11, showMoon: true },
    nested: ['hour'],
    compose: ({ hour, ...rest }) => ({
      ...rest,
      sunrise: '2026-12-20T08:13:00+01:00',
      sunset: '2026-12-20T16:44:00+01:00',
      sunshineSeconds: 9000,
      now: `2026-12-20T${String(Math.floor(Number(hour))).padStart(2, '0')}:${String(Math.round((Number(hour) % 1) * 60)).padStart(2, '0')}:00+01:00`,
    }),
    controls: [
      { key: 'hour', type: 'slider', min: 6, max: 19, step: 0.25 },
      { key: 'showMoon', type: 'boolean' },
    ],
    simulate: { key: 'hour', min: 8, max: 17, step: 0.5 },
  },
  {
    name: 'WeatherWarnings',
    component: WeatherWarnings,
    defaults: {},
    fixed: { warnings: warningSamples },
    controls: [],
  },
  {
    name: 'ForecastComparison',
    component: ForecastComparison,
    defaults: { metric: 'temperature', height: 200 },
    fixed: { sources: comparisonSamples },
    controls: [
      { key: 'metric', type: 'select', options: ['temperature', 'precipitation', 'windSpeed'] },
      { key: 'height', type: 'slider', min: 120, max: 400, step: 10 },
    ],
  },
  {
    name: 'Barometer',
    component: Barometer,
    defaults: { value: 1012, change: -1.8, size: 180 },
    controls: [
      { key: 'value', type: 'slider', min: 960, max: 1050, step: 0.5 },
      { key: 'change', type: 'slider', min: -6, max: 6, step: 0.1 },
      { key: 'size', type: 'slider', min: 120, max: 300, step: 10 },
    ],
    simulate: { key: 'value', min: 985, max: 1035, step: 2 },
  },
  {
    name: 'LocationSearch',
    component: LocationSearch,
    defaults: { minLength: 2, debounceMs: 300 },
    fixed: { search: searchSample },
    controls: [
      { key: 'minLength', type: 'number', min: 1, max: 5 },
      { key: 'debounceMs', type: 'slider', min: 0, max: 1000, step: 50 },
    ],
  },
  {
    name: 'SourceStatusList',
    component: SourceStatusList,
    defaults: {},
    fixed: { sources: sourceSamples },
    controls: [],
  },
  // ---------------------------------------------------------------------------
  // Network and system
  // ---------------------------------------------------------------------------
  {
    name: 'InterfaceList',
    component: InterfaceList,
    defaults: { compact: false },
    fixed: { interfaces: interfaceSamples },
    controls: [{ key: 'compact', type: 'boolean' }],
  },
  {
    name: 'ThroughputChart',
    component: ThroughputChart,
    defaults: { height: 180 },
    fixed: { points: throughputSamples },
    controls: [{ key: 'height', type: 'slider', min: 120, max: 400, step: 10 }],
  },
  {
    name: 'ProbeList',
    component: ProbeList,
    defaults: { warnLatency: 150 },
    fixed: { probes: probeSamples },
    controls: [{ key: 'warnLatency', type: 'slider', min: 10, max: 500, step: 10 }],
  },
  {
    name: 'ConnectionStateBar',
    component: ConnectionStateBar,
    defaults: {},
    fixed: { states: stateSamples },
    controls: [],
  },
  {
    name: 'PortTable',
    component: PortTable,
    defaults: {},
    fixed: { ports: portSamples },
    controls: [],
  },
  {
    name: 'CoreLoadGrid',
    component: CoreLoadGrid,
    defaults: { cores: 8, load: 45, warnAt: 70, errorAt: 90 },
    nested: ['cores', 'load'],
    compose: ({ cores, load, ...rest }) => ({
      ...rest,
      cores: Array.from({ length: Number(cores) }, (_, i) => Math.min(100, Math.max(0, Number(load) + Math.sin(i * 1.7) * 35))),
    }),
    controls: [
      { key: 'cores', type: 'slider', min: 1, max: 64, step: 1 },
      { key: 'load', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'warnAt', type: 'slider', min: 10, max: 100, step: 5 },
      { key: 'errorAt', type: 'slider', min: 10, max: 100, step: 5 },
    ],
    simulate: { key: 'load', min: 5, max: 95, step: 10 },
  },
  {
    name: 'MemoryBar',
    component: MemoryBar,
    defaults: { totalGb: 16, usedGb: 11.2, swapTotalGb: 4, swapUsedGb: 0.6 },
    nested: ['totalGb', 'usedGb', 'swapTotalGb', 'swapUsedGb'],
    compose: (v) => ({
      total: Number(v.totalGb) * 1024 ** 3,
      used: Math.min(Number(v.usedGb), Number(v.totalGb)) * 1024 ** 3,
      swapTotal: Number(v.swapTotalGb) * 1024 ** 3,
      swapUsed: Math.min(Number(v.swapUsedGb), Number(v.swapTotalGb)) * 1024 ** 3,
    }),
    controls: [
      { key: 'totalGb', type: 'select', options: [4, 8, 16, 32, 64] },
      { key: 'usedGb', type: 'slider', min: 0, max: 64, step: 0.1 },
      { key: 'swapTotalGb', type: 'select', options: [0, 2, 4, 8] },
      { key: 'swapUsedGb', type: 'slider', min: 0, max: 8, step: 0.1 },
    ],
    simulate: { key: 'usedGb', min: 4, max: 15.8, step: 0.6 },
  },
  {
    name: 'DiskUsageList',
    component: DiskUsageList,
    defaults: { warnAt: 80, errorAt: 92 },
    fixed: { disks: diskSamples },
    controls: [
      { key: 'warnAt', type: 'slider', min: 50, max: 100, step: 1 },
      { key: 'errorAt', type: 'slider', min: 50, max: 100, step: 1 },
    ],
  },
  {
    name: 'ProcessTable',
    component: ProcessTable,
    defaults: {},
    fixed: { processes: processSamples },
    controls: [],
  },
  {
    name: 'DatastoreStatus',
    component: DatastoreStatus,
    defaults: {},
    fixed: { stores: datastoreSamples },
    controls: [],
  },
  // ---------------------------------------------------------------------------
  // Relationship
  // ---------------------------------------------------------------------------
  {
    name: 'TogetherCounter',
    component: TogetherCounter,
    defaults: { partnerA: 'Alex', partnerB: 'Sam', since: '2020-10-21', today: '2026-12-20' },
    controls: [
      { key: 'partnerA', type: 'text' },
      { key: 'partnerB', type: 'text' },
      { key: 'since', type: 'text' },
      { key: 'today', type: 'text' },
    ],
  },
  {
    name: 'DateCountdownList',
    component: DateCountdownList,
    defaults: { limit: 0, removable: false },
    fixed: { items: countdownSamples },
    controls: [
      { key: 'limit', type: 'number', min: 0, max: 10 },
      { key: 'removable', type: 'boolean' },
    ],
  },
  {
    name: 'MoodTracker',
    component: MoodTracker,
    defaults: { partnerA: 'Alex', partnerB: 'Sam', days: 14, today: '2026-12-20', editable: true },
    fixed: { entries: moodSamples },
    controls: [
      { key: 'partnerA', type: 'text' },
      { key: 'partnerB', type: 'text' },
      { key: 'days', type: 'slider', min: 7, max: 30, step: 1 },
      { key: 'editable', type: 'boolean' },
    ],
  },
  {
    name: 'ExpenseSplit',
    component: ExpenseSplit,
    defaults: { partnerA: 'Alex', partnerB: 'Sam', currency: 'CHF', editable: true, maxItems: 10 },
    fixed: { expenses: expenseSamples },
    controls: [
      { key: 'partnerA', type: 'text' },
      { key: 'partnerB', type: 'text' },
      { key: 'currency', type: 'select', options: ['CHF', 'EUR', 'USD'] },
      { key: 'editable', type: 'boolean' },
      { key: 'maxItems', type: 'number', min: 1, max: 20 },
    ],
  },
  {
    name: 'NoteBoard',
    component: NoteBoard,
    defaults: { editable: true },
    fixed: { notes: noteSamples },
    controls: [{ key: 'editable', type: 'boolean' }],
  },
  {
    name: 'BucketList',
    component: BucketList,
    defaults: { editable: true },
    fixed: { items: bucketSamples },
    controls: [{ key: 'editable', type: 'boolean' }],
  },
  // ---------------------------------------------------------------------------
  // Home automation
  // ---------------------------------------------------------------------------
  {
    name: 'DeviceStatusChip',
    component: DeviceStatusChip,
    defaults: { status: 'online', size: 'small' },
    controls: [
      { key: 'status', type: 'select', options: ['online', 'offline', 'disabled', 'updating', 'restarting'] },
      { key: 'size', type: 'select', options: ['small', 'default'] },
    ],
  },
  {
    name: 'DeviceTree',
    component: DeviceTree,
    defaults: { filter: '', selectedId: 2 },
    fixed: { devices: deviceSamples },
    controls: [
      { key: 'filter', type: 'text' },
      { key: 'selectedId', type: 'number', min: 1, max: 7 },
    ],
  },
  {
    name: 'DeviceConfigForm',
    component: DeviceConfigForm,
    defaults: { readonly: false, saving: false },
    fixed: { fields: configFieldSamples, modelValue: { dashboard: 'home', brightness: 70, screen_timeout: 300, kiosk: true, label: 'Küche' } },
    controls: [
      { key: 'readonly', type: 'boolean' },
      { key: 'saving', type: 'boolean' },
    ],
  },
  {
    name: 'PairingPanel',
    component: PairingPanel,
    defaults: { gatewayName: 'Zigbee Koordinator', active: true, disabled: false },
    nested: ['active'],
    fixed: { candidates: candidateSamples },
    compose: ({ active, ...rest }, fixed) => ({ ...fixed, ...rest, expiresAt: active ? new Date(Date.now() + 120_000).toISOString() : null }),
    controls: [
      { key: 'gatewayName', type: 'text' },
      { key: 'active', type: 'boolean' },
      { key: 'disabled', type: 'boolean' },
    ],
  },
  {
    name: 'PermissionMatrix',
    component: PermissionMatrix,
    defaults: { highlight: 'controller' },
    fixed: { permissions: permissionSamples, roles: ['admin', 'controller', 'viewer'] },
    controls: [{ key: 'highlight', type: 'select', options: ['admin', 'controller', 'viewer'] }],
  },
  {
    name: 'AuditTimeline',
    component: AuditTimeline,
    defaults: { maxItems: 100 },
    fixed: { events: auditSamples },
    controls: [{ key: 'maxItems', type: 'number', min: 1, max: 100 }],
  },

  // ---------------------------------------------------------------------------
  // Git-backed documents
  // ---------------------------------------------------------------------------
  {
    name: 'MarkdownView',
    component: MarkdownView,
    defaults: { source: markdownSample },
    controls: [{ key: 'source', type: 'text' }],
  },
  {
    name: 'MarkdownEditor',
    component: MarkdownEditor,
    defaults: { modelValue: markdownSample, mode: 'split', readonly: false, rows: 14 },
    controls: [
      { key: 'mode', type: 'select', options: ['edit', 'split', 'preview'] },
      { key: 'readonly', type: 'boolean' },
      { key: 'rows', type: 'slider', min: 6, max: 30, step: 1 },
    ],
  },
  {
    name: 'FileTree',
    component: FileTree,
    defaults: { selected: 'projekte/heizung-wartung.md', rootLabel: 'All' },
    fixed: { files: fileSamples },
    controls: [{ key: 'selected', type: 'select', options: fileSamples.map((f) => f.path) }],
  },
  {
    name: 'TagCloud',
    component: TagCloud,
    defaults: { modelValue: 'haus' },
    fixed: { tags: { haus: 5, rezepte: 3, projekte: 2, ferien: 1 } },
    controls: [{ key: 'modelValue', type: 'select', options: ['haus', 'rezepte', 'projekte', 'ferien'] }],
  },
  {
    name: 'CommitHistory',
    component: CommitHistory,
    defaults: { selected: commitSamples[1]!.sha },
    fixed: { commits: commitSamples },
    controls: [{ key: 'selected', type: 'select', options: commitSamples.map((c) => c.sha) }],
  },
  {
    name: 'TextDiff',
    component: TextDiff,
    defaults: { context: 2 },
    fixed: { before: markdownBefore, after: markdownSample },
    controls: [{ key: 'context', type: 'slider', min: 0, max: 10, step: 1 }],
  },
  {
    name: 'RepoStatusCard',
    component: RepoStatusCard,
    defaults: { state: 'ahead', canSync: true, canResolve: true, compact: false },
    nested: ['state'],
    compose: ({ state, ...rest }) => ({
      ...rest,
      status: {
        ...repoStatusSample,
        state,
        remote: state === 'local' ? '' : repoStatusSample.remote,
        lastError: state === 'error' ? 'git fetch failed: Could not resolve host' : state === 'conflict' ? 'Remote changes conflict with local changes' : null,
      },
    }),
    controls: [
      { key: 'state', type: 'select', options: ['local', 'synced', 'ahead', 'behind', 'conflict', 'error', 'unavailable'] },
      { key: 'canSync', type: 'boolean' },
      { key: 'canResolve', type: 'boolean' },
      { key: 'compact', type: 'boolean' },
    ],
  },
  {
    name: 'TaskListEditor',
    component: TaskListEditor,
    defaults: { editable: true, today: '2026-12-20' },
    fixed: { items: taskSamples },
    controls: [{ key: 'editable', type: 'boolean' }],
  },
  {
    name: 'LedgerTable',
    component: LedgerTable,
    defaults: { currency: 'CHF', editable: true },
    fixed: { entries: ledgerSamples },
    controls: [
      { key: 'currency', type: 'select', options: ['CHF', 'EUR', 'USD'] },
      { key: 'editable', type: 'boolean' },
    ],
  },
  {
    name: 'CategoryBreakdown',
    component: CategoryBreakdown,
    defaults: { currency: 'CHF', maxItems: 10 },
    fixed: { categories: categorySamples },
    controls: [{ key: 'maxItems', type: 'number', min: 1, max: 10 }],
  },
  {
    name: 'MonthSwitcher',
    component: MonthSwitcher,
    defaults: { modelValue: '2026-11', max: '2026-12' },
    controls: [{ key: 'modelValue', type: 'text' }],
  },

  // ---------------------------------------------------------------------------
  // Process
  // ---------------------------------------------------------------------------
  {
    name: 'PipeSegment',
    component: PipeSegment,
    defaults: { length: 260, orientation: 'horizontal', flowing: true, direction: 'forward', rate: 0.6, color: 'info', thickness: 8, label: 'Cooling water', arrow: true },
    controls: [
      { key: 'length', type: 'slider', min: 80, max: 480, step: 10 },
      { key: 'orientation', type: 'select', options: ['horizontal', 'vertical'] },
      { key: 'flowing', type: 'boolean' },
      { key: 'direction', type: 'select', options: ['forward', 'reverse'] },
      { key: 'rate', type: 'slider', min: 0.05, max: 1, step: 0.05 },
      { key: 'color', type: 'select', options: ['info', 'primary', 'success', 'warning', 'error'] },
      { key: 'thickness', type: 'slider', min: 4, max: 16, step: 1 },
      { key: 'label', type: 'text' },
      { key: 'arrow', type: 'boolean' },
    ],
  },
  {
    name: 'ControlValve',
    component: ControlValve,
    defaults: { position: 62, setpoint: 60, mode: 'auto', fault: false, failPosition: 'closed', size: 160, label: 'TV-201' },
    controls: [
      { key: 'position', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'setpoint', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'mode', type: 'select', options: ['auto', 'manual', 'cascade'] },
      { key: 'fault', type: 'boolean' },
      { key: 'failPosition', type: 'select', options: ['closed', 'open'] },
      { key: 'size', type: 'slider', min: 100, max: 280, step: 10 },
      { key: 'label', type: 'text' },
    ],
    simulate: { key: 'position', min: 0, max: 100, step: 6 },
  },
  {
    name: 'MotorDrive',
    component: MotorDrive,
    defaults: { state: 'running', speed: 1120, maxSpeed: 1500, current: 8.4, ratedCurrent: 10, frequency: 37.3, direction: 'cw', size: 150, label: 'M-301 Agitator' },
    controls: [
      { key: 'state', type: 'select', options: ['stopped', 'starting', 'running', 'fault', 'maintenance'] },
      { key: 'speed', type: 'slider', min: 0, max: 1500, step: 10 },
      { key: 'maxSpeed', type: 'number', min: 100 },
      { key: 'current', type: 'number', min: 0 },
      { key: 'ratedCurrent', type: 'number', min: 0 },
      { key: 'frequency', type: 'number', min: 0, max: 100 },
      { key: 'direction', type: 'select', options: ['cw', 'ccw'] },
      { key: 'size', type: 'slider', min: 100, max: 240, step: 10 },
      { key: 'label', type: 'text' },
    ],
    simulate: { key: 'speed', min: 0, max: 1500, step: 80 },
  },
  {
    name: 'HeatExchanger',
    component: HeatExchanger,
    defaults: { hotIn: 82, hotOut: 54, coldIn: 18, coldOut: 46, unit: '°C', decimals: 1, active: true, width: 320, label: 'WT-101' },
    controls: [
      { key: 'hotIn', type: 'slider', min: 0, max: 150, step: 0.5 },
      { key: 'hotOut', type: 'slider', min: 0, max: 150, step: 0.5 },
      { key: 'coldIn', type: 'slider', min: 0, max: 150, step: 0.5 },
      { key: 'coldOut', type: 'slider', min: 0, max: 150, step: 0.5 },
      { key: 'unit', type: 'text' },
      { key: 'decimals', type: 'number', min: 0, max: 2 },
      { key: 'active', type: 'boolean' },
      { key: 'width', type: 'slider', min: 220, max: 480, step: 10 },
      { key: 'label', type: 'text' },
    ],
  },
  {
    name: 'ConveyorBelt',
    component: ConveyorBelt,
    defaults: { running: true, speed: 0.8, maxSpeed: 2, unit: 'm/s', items: 4, jam: false, direction: 'forward', length: 360, label: 'FB-01' },
    controls: [
      { key: 'running', type: 'boolean' },
      { key: 'speed', type: 'slider', min: 0, max: 2, step: 0.1 },
      { key: 'items', type: 'slider', min: 0, max: 8, step: 1 },
      { key: 'jam', type: 'boolean' },
      { key: 'direction', type: 'select', options: ['forward', 'reverse'] },
      { key: 'length', type: 'slider', min: 200, max: 520, step: 20 },
      { key: 'unit', type: 'text' },
      { key: 'label', type: 'text' },
    ],
  },
  {
    name: 'MixerTank',
    component: MixerTank,
    defaults: { level: 58, capacity: 2000, unit: 'L', temperature: 64.5, temperatureUnit: '°C', agitatorRunning: true, agitatorSpeed: 90, heating: true, cooling: false, color: 'info', highAlarm: 90, lowAlarm: 10, width: 180, height: 240, label: 'R-101 Reactor' },
    controls: [
      { key: 'level', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'capacity', type: 'number', min: 0 },
      { key: 'temperature', type: 'slider', min: 0, max: 120, step: 0.5 },
      { key: 'agitatorRunning', type: 'boolean' },
      { key: 'agitatorSpeed', type: 'slider', min: 10, max: 300, step: 10 },
      { key: 'heating', type: 'boolean' },
      { key: 'cooling', type: 'boolean' },
      { key: 'color', type: 'select', options: ['info', 'primary', 'secondary', 'success', 'warning'] },
      { key: 'highAlarm', type: 'number', min: 0, max: 100 },
      { key: 'lowAlarm', type: 'number', min: 0, max: 100 },
      { key: 'label', type: 'text' },
    ],
    simulate: { key: 'level', min: 0, max: 100, step: 4 },
  },
  {
    name: 'SiloLevel',
    component: SiloLevel,
    defaults: { level: 46, capacity: 60, unit: 't', color: 'warning', highAlarm: 90, lowAlarm: 15, filling: false, discharging: true, width: 140, height: 240, label: 'Silo S-02' },
    controls: [
      { key: 'level', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'capacity', type: 'number', min: 0 },
      { key: 'unit', type: 'text' },
      { key: 'color', type: 'select', options: ['warning', 'secondary', 'primary', 'info'] },
      { key: 'highAlarm', type: 'number', min: 0, max: 100 },
      { key: 'lowAlarm', type: 'number', min: 0, max: 100 },
      { key: 'filling', type: 'boolean' },
      { key: 'discharging', type: 'boolean' },
      { key: 'label', type: 'text' },
    ],
    simulate: { key: 'level', min: 0, max: 100, step: 3 },
  },
  {
    name: 'FlowMeter',
    component: FlowMeter,
    defaults: { value: 42.6, unit: 'm³/h', max: 80, total: 18452, totalUnit: 'm³', decimals: 1, lowCut: 0.5, alarmHigh: 70, tag: 'FIT-101', label: 'Feed' },
    controls: [
      { key: 'value', type: 'slider', min: 0, max: 80, step: 0.1 },
      { key: 'unit', type: 'text' },
      { key: 'max', type: 'number', min: 1 },
      { key: 'total', type: 'number', min: 0 },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
      { key: 'lowCut', type: 'number', min: 0 },
      { key: 'alarmHigh', type: 'number', min: 0 },
      { key: 'tag', type: 'text' },
      { key: 'label', type: 'text' },
    ],
    simulate: { key: 'value', min: 0, max: 80, step: 4 },
  },
  {
    name: 'PidFaceplate',
    component: PidFaceplate,
    defaults: { pv: 63.4, sp: 65, out: 48, mode: 'auto', unit: '°C', min: 0, max: 100, decimals: 1, step: 0.5, alarmHigh: 85, alarmLow: null, editable: true, allowCascade: true, tag: 'TIC-101', label: 'Reactor temperature' },
    controls: [
      { key: 'pv', type: 'slider', min: 0, max: 100, step: 0.1 },
      { key: 'sp', type: 'slider', min: 0, max: 100, step: 0.5 },
      { key: 'out', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'mode', type: 'select', options: ['auto', 'manual', 'cascade'] },
      { key: 'unit', type: 'text' },
      { key: 'decimals', type: 'number', min: 0, max: 3 },
      { key: 'step', type: 'select', options: [0.1, 0.5, 1, 5] },
      { key: 'alarmHigh', type: 'number' },
      { key: 'editable', type: 'boolean' },
      { key: 'allowCascade', type: 'boolean' },
      { key: 'tag', type: 'text' },
      { key: 'label', type: 'text' },
    ],
    simulate: { key: 'pv', min: 40, max: 90, step: 1.5 },
  },
  {
    name: 'SequenceSteps',
    component: SequenceSteps,
    defaults: { showTransitions: true, startNumber: 0 },
    fixed: { steps: sequenceSample },
    controls: [
      { key: 'showTransitions', type: 'boolean' },
      { key: 'startNumber', type: 'number', min: 0, max: 100 },
    ],
  },
  {
    name: 'InterlockList',
    component: InterlockList,
    defaults: { title: 'Start agitator M-301', canBypass: false },
    fixed: { items: interlockSample },
    controls: [
      { key: 'title', type: 'text' },
      { key: 'canBypass', type: 'boolean' },
    ],
  },
  {
    name: 'BatchProgress',
    component: BatchProgress,
    defaults: { batchId: 'B-2026-0412', recipe: 'Yoghurt 1.5 %', state: 'running', startedAt: '2026-12-20T07:12:00Z', estimatedEnd: '2026-12-20T11:40:00Z' },
    fixed: { phases: batchSample },
    controls: [
      { key: 'batchId', type: 'text' },
      { key: 'recipe', type: 'text' },
      { key: 'state', type: 'select', options: ['idle', 'running', 'held', 'complete', 'aborted'] },
    ],
  },

  // ---------------------------------------------------------------------------
  // Smart home
  // ---------------------------------------------------------------------------
  {
    name: 'DeviceTile',
    component: DeviceTile,
    defaults: { editable: true, showRoom: true, showVendor: true },
    fixed: { device: smartLamp },
    controls: [
      { key: 'editable', type: 'boolean' },
      { key: 'showRoom', type: 'boolean' },
      { key: 'showVendor', type: 'boolean' },
    ],
  },
  {
    name: 'LightControl',
    component: LightControl,
    defaults: { disabled: false },
    fixed: { state: smartLamp.state, capabilities: smartLamp.capabilities },
    controls: [{ key: 'disabled', type: 'boolean' }],
  },
  {
    name: 'ColorWheel',
    component: ColorWheel,
    defaults: { size: 180, disabled: false },
    model: '#ff8a3d',
    controls: [
      { key: 'size', type: 'slider', min: 100, max: 300, step: 10 },
      { key: 'disabled', type: 'boolean' },
    ],
  },
  {
    name: 'ThermostatDial',
    component: ThermostatDial,
    defaults: { temperature: 20.7, setpoint: 21.5, coolSetpoint: 25, mode: 'heat', hvac: 'heating', humidity: 44, min: 5, max: 35, step: 0.5, unit: '°C', editable: true, size: 220 },
    fixed: { modes: ['off', 'heat', 'cool', 'heatcool', 'eco'] },
    controls: [
      { key: 'temperature', type: 'slider', min: 5, max: 35, step: 0.1 },
      { key: 'setpoint', type: 'slider', min: 5, max: 35, step: 0.5 },
      { key: 'coolSetpoint', type: 'slider', min: 5, max: 35, step: 0.5 },
      { key: 'mode', type: 'select', options: ['off', 'heat', 'cool', 'heatcool', 'auto', 'eco'] },
      { key: 'hvac', type: 'select', options: ['idle', 'heating', 'cooling', 'off'] },
      { key: 'step', type: 'select', options: [0.1, 0.5, 1] },
      { key: 'unit', type: 'text' },
      { key: 'editable', type: 'boolean' },
      { key: 'size', type: 'slider', min: 160, max: 320, step: 10 },
    ],
    simulate: { key: 'temperature', min: 18, max: 23, step: 0.2 },
  },
  {
    name: 'RoomCard',
    component: RoomCard,
    defaults: { name: 'Wohnzimmer', devices: 6, lightsOn: 2, lightsTotal: 3, temperature: 21.3, humidity: 44, brightness: 60, alerts: 0, editable: true, icon: 'mdi-sofa-outline' },
    controls: [
      { key: 'name', type: 'text' },
      { key: 'devices', type: 'number', min: 0 },
      { key: 'lightsOn', type: 'number', min: 0 },
      { key: 'lightsTotal', type: 'number', min: 0 },
      { key: 'temperature', type: 'slider', min: 10, max: 30, step: 0.1 },
      { key: 'alerts', type: 'number', min: 0 },
      { key: 'editable', type: 'boolean' },
      { key: 'icon', type: 'select', options: ['mdi-sofa-outline', 'mdi-bed-outline', 'mdi-silverware-fork-knife', 'mdi-shower', 'mdi-door'] },
    ],
  },
  {
    name: 'SceneGrid',
    component: SceneGrid,
    defaults: { editable: true, groupByRoom: true, showVendor: true },
    fixed: { scenes: smartScenes },
    controls: [
      { key: 'editable', type: 'boolean' },
      { key: 'groupByRoom', type: 'boolean' },
      { key: 'showVendor', type: 'boolean' },
    ],
  },
  {
    name: 'LockControl',
    component: LockControl,
    defaults: { state: 'locked', editable: true, canUnlock: true, confirmSeconds: 5 },
    controls: [
      { key: 'state', type: 'select', options: ['locked', 'unlocked', 'jammed', 'unknown'] },
      { key: 'editable', type: 'boolean' },
      { key: 'canUnlock', type: 'boolean' },
      { key: 'confirmSeconds', type: 'number', min: 2, max: 30 },
    ],
  },
  {
    name: 'ShadeControl',
    component: ShadeControl,
    defaults: { level: 65, editable: true, width: 120 },
    controls: [
      { key: 'level', type: 'slider', min: 0, max: 100, step: 5 },
      { key: 'editable', type: 'boolean' },
      { key: 'width', type: 'slider', min: 80, max: 200, step: 10 },
    ],
  },
  {
    name: 'BridgePairing',
    component: BridgePairing,
    defaults: { busy: false, discovering: false, paired: false, window: 30 },
    fixed: { candidates: [{ id: 'ecb5fafffe0a1b2c', host: '192.168.1.20' }] },
    controls: [
      { key: 'busy', type: 'boolean' },
      { key: 'discovering', type: 'boolean' },
      { key: 'paired', type: 'boolean' },
      { key: 'window', type: 'number', min: 10, max: 60 },
    ],
  },
  {
    name: 'ConnectionCard',
    component: ConnectionCard,
    defaults: { vendor: 'smartthings', state: 'connected', devices: 12, authMode: 'oauth', account: 'Zuhause', canManage: true, lastSync: '2026-12-26T07:10:00Z', tokenExpiresAt: '2026-12-27T07:10:00Z', message: '' },
    controls: [
      { key: 'vendor', type: 'select', options: ['hue', 'smartthings', 'google', 'demo'] },
      { key: 'state', type: 'select', options: ['unconfigured', 'auth_required', 'connecting', 'connected', 'error', 'disabled'] },
      { key: 'devices', type: 'number', min: 0 },
      { key: 'authMode', type: 'select', options: ['local', 'token', 'oauth', 'demo'] },
      { key: 'message', type: 'text' },
      { key: 'canManage', type: 'boolean' },
    ],
  },
  {
    name: 'VendorBadge',
    component: VendorBadge,
    defaults: { vendor: 'hue', size: 'default', short: false },
    controls: [
      { key: 'vendor', type: 'select', options: ['hue', 'smartthings', 'google', 'demo'] },
      { key: 'size', type: 'select', options: ['small', 'default'] },
      { key: 'short', type: 'boolean' },
    ],
  },
  {
    name: 'BatteryIndicator',
    component: BatteryIndicator,
    defaults: { level: 64, low: 20, showValue: true },
    controls: [
      { key: 'level', type: 'slider', min: 0, max: 100, step: 1 },
      { key: 'low', type: 'number', min: 5, max: 50 },
      { key: 'showValue', type: 'boolean' },
    ],
    simulate: { key: 'level', min: 0, max: 100, step: 7 },
  },
]

/** The three originally requested components; the rest are the extended set. */
const CORE = new Set(['RadialGauge', 'DigitalDigit', 'StateOfCharge'])
const HOME = new Set([
  'WeatherCard',
  'CalendarView',
  'TodoList',
  'PlantCard',
  'ThermostatControl',
  'EntityTile',
  'AirQualityCard',
  'WindCompass',
  'WasteSchedule',
  'PriceForecast',
  'PresenceList',
])
const WEATHER = new Set([
  'WeatherNow',
  'HourlyForecast',
  'TemperatureChart',
  'PrecipitationChart',
  'DailyForecast',
  'AirQualityIndex',
  'PollenForecast',
  'UvIndexMeter',
  'SunTimes',
  'WeatherWarnings',
  'ForecastComparison',
  'Barometer',
  'LocationSearch',
  'SourceStatusList',
])
const INFRASTRUCTURE = new Set([
  'InterfaceList',
  'ThroughputChart',
  'ProbeList',
  'ConnectionStateBar',
  'PortTable',
  'CoreLoadGrid',
  'MemoryBar',
  'DiskUsageList',
  'ProcessTable',
  'DatastoreStatus',
])
const RELATIONSHIP = new Set(['TogetherCounter', 'DateCountdownList', 'MoodTracker', 'ExpenseSplit', 'NoteBoard', 'BucketList'])
const DOCUMENTS = new Set([
  'MarkdownView',
  'MarkdownEditor',
  'FileTree',
  'TagCloud',
  'CommitHistory',
  'TextDiff',
  'RepoStatusCard',
  'TaskListEditor',
  'LedgerTable',
  'CategoryBreakdown',
  'MonthSwitcher',
])
const AUTOMATION = new Set(['DeviceStatusChip', 'DeviceTree', 'DeviceConfigForm', 'PairingPanel', 'PermissionMatrix', 'AuditTimeline'])
const SMARTHOME = new Set([
  'DeviceTile',
  'LightControl',
  'ColorWheel',
  'ThermostatDial',
  'RoomCard',
  'SceneGrid',
  'LockControl',
  'ShadeControl',
  'BridgePairing',
  'ConnectionCard',
  'VendorBadge',
  'BatteryIndicator',
])
const CALENDAR = new Set([
  'PlannerCalendar',
  'PlannerMonth',
  'PlannerTimeGrid',
  'PlannerAgenda',
  'MiniCalendar',
  'EventEditor',
  'RecurrencePicker',
  'EventCard',
  'DueTodoList',
  'TodoQuickAdd',
])
const PROCESS = new Set([
  'ProcessSymbol',
  'TankLevel',
  'PipeSegment',
  'ControlValve',
  'MotorDrive',
  'HeatExchanger',
  'ConveyorBelt',
  'MixerTank',
  'SiloLevel',
  'FlowMeter',
  'PidFaceplate',
  'SequenceSteps',
  'InterlockList',
  'BatchProgress',
])
const OPERATIONS = new Set([
  'TimeSeriesChart',
  'KpiTile',
  'Sparkline',
  'AlarmList',
  'StatusHistoryBar',
  'SetpointControl',
  'FreshnessIndicator',
  'PropertyList',
  'LogViewer',
])

const CATEGORY_SETS: [Set<string>, string][] = [
  [CORE, 'customCore'],
  [OPERATIONS, 'customOperations'],
  [HOME, 'customHome'],
  [WEATHER, 'customWeather'],
  [INFRASTRUCTURE, 'customInfrastructure'],
  [RELATIONSHIP, 'customRelationship'],
  [AUTOMATION, 'customAutomation'],
  [DOCUMENTS, 'customDocuments'],
  [PROCESS, 'customProcess'],
  [SMARTHOME, 'customSmartHome'],
  [CALENDAR, 'customCalendar'],
]
const categoryOf = (name: string) => CATEGORY_SETS.find(([set]) => set.has(name))?.[1] ?? 'customExtended'

export const customEntries: CatalogEntry[] = defs.map(({ name, component, ...descriptor }) => ({
  source: 'custom',
  name,
  category: categoryOf(name),
  load: async () => component,
  custom: { component, ...descriptor },
}))
