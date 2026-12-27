// -----------------------------------------------------------------------------
// Public types of the component library
// -----------------------------------------------------------------------------

/** Value range rendered in a specific color (theme color name or CSS color). */
export interface Zone {
  from: number
  to: number
  color: string
}

export type LedState = 'ok' | 'warning' | 'error' | 'info' | 'off'
export type BlinkMode = false | 'slow' | 'fast'

export interface StackLightLayer {
  color: string
  state: 'off' | 'on' | 'blink'
  label?: string
}

export interface TrendSeries {
  name: string
  color?: string
  values: readonly number[]
}

export interface SankeyNodeInput {
  id: string
  name: string
  color?: string
}

export interface SankeyLinkInput {
  source: string
  target: string
  value: number
}

export interface NetworkNode {
  id: string
  label: string
  group?: string
  size?: number
}

export interface NetworkLink {
  source: string
  target: string
  weight?: number
}

export type BarcodeType =
  | 'qrcode'
  | 'datamatrix'
  | 'azteccode'
  | 'pdf417'
  | 'code128'
  | 'code39'
  | 'ean13'
  | 'ean8'
  | 'upca'
  | 'interleaved2of5'

export interface ActivityDatum {
  date: string // ISO date YYYY-MM-DD
  count: number
}

export interface CodeStudioLabels {
  type: string
  text: string
  scale: string
  color: string
  background: string
  includeText: string
  download: string
  presets: string
}

// -----------------------------------------------------------------------------
// Home dashboard components (structurally compatible with @app/api types)
// -----------------------------------------------------------------------------
export interface CalendarEventInput {
  id: string
  title: string
  start: string | Date
  end: string | Date
  allDay: boolean
  color?: string
  location?: string | null
  calendarId?: string
}

export type CalendarViewMode = 'month' | 'week' | 'agenda'

export interface TodoEntry {
  id: string
  summary: string
  status: 'needs_action' | 'completed'
  due?: string | null
  description?: string | null
}

export type PlantHealthState = 'ok' | 'thirsty' | 'overwatered' | 'needs_fertilizer' | 'unknown'

export interface PlantInfo {
  name: string
  species?: string
  location?: string
  health: PlantHealthState
  light?: 'low' | 'medium' | 'bright' | 'direct'
  moistureMin: number
  moistureMax: number
  wateringIntervalDays: number
  daysUntilWatering?: number | null
  lastWatered?: string | null
  sensor?: { moisture?: number | null; temperature?: number | null; illuminance?: number | null } | null
}

export type WeatherConditionName =
  | 'clear-night'
  | 'cloudy'
  | 'exceptional'
  | 'fog'
  | 'hail'
  | 'lightning'
  | 'lightning-rainy'
  | 'partlycloudy'
  | 'pouring'
  | 'rainy'
  | 'snowy'
  | 'snowy-rainy'
  | 'sunny'
  | 'windy'
  | 'windy-variant'

export interface WeatherForecastItem {
  datetime: string
  condition?: WeatherConditionName | null
  temperature?: number | null
  templow?: number | null
  precipitationProbability?: number | null
  isDaytime?: boolean | null
}

export interface WeatherData {
  location: string
  condition: WeatherConditionName | null
  temperature: number | null
  apparentTemperature?: number | null
  humidity?: number | null
  pressure?: number | null
  windSpeed?: number | null
  windBearing?: number | null
  uvIndex?: number | null
  temperatureUnit?: string
  windSpeedUnit?: string
  daily: WeatherForecastItem[]
  hourly: WeatherForecastItem[]
}

// -----------------------------------------------------------------------------
// Dashboard / operations
// -----------------------------------------------------------------------------
export type Severity = 'critical' | 'warning' | 'info'

export interface AlarmEntry {
  id: string
  severity: Severity
  message: string
  /** ISO timestamp or epoch milliseconds */
  time: string | number
  source?: string
  acknowledged?: boolean
}

export type HistoryState = 'ok' | 'warning' | 'error' | 'unknown'

export interface HistoryBucket {
  /** Label shown in the tooltip, e.g. an hour or a date */
  label: string
  state: HistoryState
  note?: string
}

export interface PropertyItem {
  label: string
  value: string | number | boolean | null | undefined
  unit?: string
  /** Monospace rendering (IDs, addresses, versions) */
  mono?: boolean
  copyable?: boolean
}

export type LogLevel = 'debug' | 'info' | 'warning' | 'error'

export interface LogEntry {
  /** ISO timestamp or epoch milliseconds */
  time?: string | number
  level: LogLevel
  message: string
  source?: string
}

// -----------------------------------------------------------------------------
// Home
// -----------------------------------------------------------------------------
export type HvacMode = 'heat' | 'cool' | 'auto' | 'off'
export type HvacAction = 'heating' | 'cooling' | 'idle' | 'off'

export interface WastePickup {
  /** Local date YYYY-MM-DD */
  date: string
  type: string
  color?: string
}

export interface PricePoint {
  /** ISO start of the interval (hourly) */
  start: string
  price: number
}

export interface PresencePerson {
  id: string
  name: string
  /** 'home', 'not_home' or a zone name such as 'Arbeit' */
  state: string
  /** ISO timestamp of the last state change */
  since?: string | null
}

// -----------------------------------------------------------------------------
// Charts
// -----------------------------------------------------------------------------
export interface ChartSeries {
  name: string
  values: readonly (number | null)[]
  /** Theme color name or CSS color */
  color?: string
  type?: 'line' | 'area' | 'bar'
  axis?: 'left' | 'right'
  dashed?: boolean
}

export type TimeFormat = 'hour' | 'time' | 'day' | 'month' | 'datetime'

// -----------------------------------------------------------------------------
// Weather
// -----------------------------------------------------------------------------
export interface WeatherNowData {
  condition: WeatherConditionName | null
  temperature: number | null
  apparentTemperature?: number | null
  humidity?: number | null
  dewPoint?: number | null
  pressure?: number | null
  cloudCover?: number | null
  visibility?: number | null
  precipitation?: number | null
  windSpeed?: number | null
  windGusts?: number | null
  windDirection?: number | null
  uvIndex?: number | null
  isDay?: boolean | null
}

export interface HourlyWeatherPoint {
  time: string
  condition?: WeatherConditionName | null
  temperature?: number | null
  apparentTemperature?: number | null
  precipitation?: number | null
  precipitationProbability?: number | null
  windSpeed?: number | null
  isDay?: boolean | null
}

export interface DailyWeatherPoint {
  date: string
  condition?: WeatherConditionName | null
  temperatureMax?: number | null
  temperatureMin?: number | null
  precipitationSum?: number | null
  precipitationProbabilityMax?: number | null
  windSpeedMax?: number | null
  uvIndexMax?: number | null
}

export interface PollutantValue {
  key: string
  label: string
  /** European AQI sub-index 0..100+ */
  index: number | null
  value?: number | null
  unit?: string
}

export type PollenSpecies = 'alder' | 'birch' | 'grass' | 'mugwort' | 'olive' | 'ragweed'

export interface PollenDayLevels {
  date: string
  alder?: number | null
  birch?: number | null
  grass?: number | null
  mugwort?: number | null
  olive?: number | null
  ragweed?: number | null
}

export type WarningSeverity = 'minor' | 'moderate' | 'severe' | 'extreme' | 'unknown'

export interface WeatherWarningItem {
  id: string
  event: string
  headline: string
  description?: string
  instruction?: string
  severity: WarningSeverity
  area?: string
  onset?: string | null
  expires?: string | null
  source?: string
  url?: string | null
}

export interface ComparisonSeries {
  source: string
  name: string
  points: readonly { time: string; temperature?: number | null; precipitation?: number | null; windSpeed?: number | null }[]
}

export interface LocationResult {
  id?: number | null
  name: string
  latitude: number
  longitude: number
  country?: string | null
  countryCode?: string | null
  admin1?: string | null
  elevation?: number | null
}

export interface DataSourceStatus {
  id: string
  name: string
  ok: boolean
  stale?: boolean
  error?: string | null
  attribution: string
  url: string
  fetchedAt?: string | null
}

// -----------------------------------------------------------------------------
// Network
// -----------------------------------------------------------------------------
export interface InterfaceInfo {
  name: string
  isUp: boolean
  speedMbps?: number | null
  mtu?: number | null
  addresses: readonly { family: string; address: string }[]
  rxRate: number
  txRate: number
  rxBytes?: number
  txBytes?: number
  errorsIn?: number
  errorsOut?: number
}

export interface ProbeInfo {
  name: string
  host: string
  port: number
  ok: boolean | null
  latencyMs: number | null
  error?: string | null
  availability?: number | null
  history: readonly { time: string; ok: boolean; latencyMs: number | null }[]
}

export interface StateCount {
  state: string
  count: number
}

export interface PortInfo {
  port: number
  protocol: string
  address: string
}

// -----------------------------------------------------------------------------
// System
// -----------------------------------------------------------------------------
export interface DiskInfo {
  mountpoint: string
  device?: string
  fstype?: string
  total: number
  used: number
  percent: number
}

export interface ProcessRow {
  pid: number
  name: string
  cpuPercent: number
  memoryPercent: number
  memoryRss?: number
  status?: string
}

export interface DatastoreInfo {
  key: string
  name: string
  ok: boolean
  version?: string | null
  latencyMs?: number | null
  uptimeSeconds?: number | null
  details?: Record<string, string>
}

// -----------------------------------------------------------------------------
// Relationship
// -----------------------------------------------------------------------------
export type ImportantDateKind = 'anniversary' | 'birthday' | 'trip' | 'event' | 'other'

export interface CountdownItem {
  id: number | string
  title: string
  kind: ImportantDateKind
  nextDate: string
  daysUntil: number
  years?: number | null
}

export interface MoodPoint {
  partner: 'a' | 'b'
  date: string
  mood: number
  note?: string
}

export interface SharedExpense {
  id: number | string
  title: string
  amount: number
  paidBy: 'a' | 'b'
  shareA: number
  date: string
  category?: string
  settled?: boolean
}

export type NoteColorName = 'yellow' | 'blue' | 'green' | 'pink' | 'grey'

export interface BoardNote {
  id: number | string
  text: string
  author: string
  color: NoteColorName
  pinned: boolean
  createdAt: string
}

export interface BucketItem {
  id: number | string
  title: string
  category: string
  cost: number
  done: boolean
  doneAt?: string | null
}

// -----------------------------------------------------------------------------
// Home automation
// -----------------------------------------------------------------------------
export type DeviceKindName = 'gateway' | 'controller' | 'viewer' | 'sensor' | 'actuator'
export type DeviceStatusName = 'online' | 'offline' | 'disabled' | 'updating' | 'restarting'

export interface DeviceNode {
  id: number
  name: string
  kind: DeviceKindName
  protocol: string
  gatewayId: number | null
  room?: string
  status: DeviceStatusName
}

export interface ConfigFieldSpec {
  key: string
  type: 'int' | 'float' | 'bool' | 'string' | 'select'
  default: string | number | boolean
  min?: number | null
  max?: number | null
  step?: number | null
  unit?: string | null
  options?: readonly string[] | null
  maxLength?: number | null
}

export interface DiscoveredDevice {
  id: string
  kind: DeviceKindName
  protocol: string
  manufacturer: string
  model: string
  address: string
  rssi: number
}

export interface PermissionRow {
  key: string
  roles: readonly string[]
}

export interface AuditEvent {
  id: number | string
  at: string
  actor: string
  action: string
  level: 'info' | 'warning' | 'error'
  message: string
  subject?: string
}

// -----------------------------------------------------------------------------
// Git-backed documents
// -----------------------------------------------------------------------------
export interface FileEntry {
  path: string
  title?: string
  pinned?: boolean
}

export interface CommitEntry {
  sha: string
  author: string
  date: string
  message: string
}

export type RepoStateName = 'local' | 'synced' | 'ahead' | 'behind' | 'conflict' | 'error' | 'unavailable'

export interface RepoStatusData {
  key: string
  title: string
  remote: string
  branch: string
  head: string | null
  ahead: number
  behind: number
  state: RepoStateName
  lastSyncAt: string | null
  lastError: string | null
  files: number
}

export type TaskPriority = 'high' | 'medium' | 'low'

export interface TaskEntry {
  id: string
  text: string
  done: boolean
  priority?: TaskPriority | null
  due?: string | null
  tags?: readonly string[]
}

export interface TaskDraft {
  text: string
  priority: TaskPriority | null
  due: string | null
  tags: string[]
}

export interface LedgerRow {
  id: string
  date: string
  description: string
  category: string
  amount: number
  kind: 'expense' | 'income'
  account?: string
}

export interface CategoryAmount {
  category: string
  amount: number
  share: number
}

export interface DiffLine {
  type: 'same' | 'added' | 'removed'
  text: string
  oldNumber: number | null
  newNumber: number | null
}

// -----------------------------------------------------------------------------
// Process
// -----------------------------------------------------------------------------
export type EquipmentState = 'stopped' | 'starting' | 'running' | 'fault' | 'maintenance'
export type ControlMode = 'auto' | 'manual' | 'cascade'
export type FlowDirection = 'forward' | 'reverse'

export interface SequenceStep {
  id: string
  name: string
  state: 'pending' | 'active' | 'done' | 'error' | 'skipped'
  /** Condition of the transition that follows this step */
  transition?: string | null
  /** Elapsed / planned time of the step in seconds */
  elapsedS?: number | null
  durationS?: number | null
}

export interface InterlockItem {
  id: string
  name: string
  ok: boolean
  bypassed?: boolean
  detail?: string | null
}

export type BatchState = 'idle' | 'running' | 'held' | 'complete' | 'aborted'

export interface BatchPhase {
  id: string
  name: string
  state: 'pending' | 'active' | 'done' | 'held' | 'error'
  /** 0..1 */
  progress: number
}

// -----------------------------------------------------------------------------
// Smart home
// -----------------------------------------------------------------------------
export type SmartVendor = 'hue' | 'smartthings' | 'google' | 'demo'
export type SmartDeviceKind =
  | 'light'
  | 'switch'
  | 'plug'
  | 'sensor'
  | 'thermostat'
  | 'lock'
  | 'shade'
  | 'camera'
  | 'doorbell'
  | 'display'
  | 'other'
export type SmartThermostatMode = 'off' | 'heat' | 'cool' | 'heatcool' | 'auto' | 'eco'
export type SmartCommandType =
  | 'on'
  | 'off'
  | 'brightness'
  | 'color_temp'
  | 'color'
  | 'thermostat_mode'
  | 'heat_setpoint'
  | 'cool_setpoint'
  | 'lock'
  | 'unlock'
  | 'shade_level'

export interface SmartCommandEvent {
  type: SmartCommandType
  value?: number | string | null
}

/** Device state as delivered by the backend; only supported fields are set */
export interface SmartDeviceStateData {
  on?: boolean | null
  brightness?: number | null
  colorTemp?: number | null
  colorTempMin?: number | null
  colorTempMax?: number | null
  color?: string | null
  temperature?: number | null
  humidity?: number | null
  illuminance?: number | null
  motion?: boolean | null
  contact?: 'open' | 'closed' | null
  battery?: number | null
  power?: number | null
  energy?: number | null
  thermostatMode?: SmartThermostatMode | null
  thermostatModes?: SmartThermostatMode[] | null
  heatSetpoint?: number | null
  coolSetpoint?: number | null
  hvac?: 'idle' | 'heating' | 'cooling' | 'off' | null
  lock?: 'locked' | 'unlocked' | 'jammed' | 'unknown' | null
  shadeLevel?: number | null
}

export interface SmartDeviceData {
  id: string
  vendor: SmartVendor
  name: string
  room?: string | null
  kind: SmartDeviceKind
  online: boolean
  capabilities: SmartCommandType[]
  state: SmartDeviceStateData
}

export interface SmartSceneData {
  id: string
  vendor: SmartVendor
  name: string
  room?: string | null
  colors?: string[]
}

export type ConnectionState = 'disabled' | 'unconfigured' | 'auth_required' | 'connecting' | 'connected' | 'error'

// -----------------------------------------------------------------------------
// Planner calendar (appointments + todos; structurally compatible with @app/api)
// -----------------------------------------------------------------------------
export type PlannerView = 'month' | 'week' | 'day' | 'agenda'
export type PlannerWeekday = 'MO' | 'TU' | 'WE' | 'TH' | 'FR' | 'SA' | 'SU'

/** One (occurrence of an) appointment. All-day: dates, end exclusive. Timed: ISO with offset. */
export interface PlannerEvent {
  id: string
  title: string
  start: string | Date
  end: string | Date
  allDay: boolean
  color?: string | null
  location?: string | null
  description?: string | null
  source?: string
  recurring?: boolean
  readonly?: boolean
}

export interface PlannerTodo {
  id: string
  text: string
  done: boolean
  /** Local date YYYY-MM-DD */
  due: string
  priority?: 'high' | 'medium' | 'low' | null
  listTitle?: string | null
  tags?: string[]
}

export interface PlannerRecurrence {
  freq: 'daily' | 'weekly' | 'monthly' | 'yearly'
  interval: number
  until?: string | null
  count?: number | null
  weekdays?: PlannerWeekday[] | null
}

/** Form state of the event editor (local wall time). */
export interface PlannerEventDraft {
  title: string
  allDay: boolean
  startDate: string
  startTime: string
  /** Last day (inclusive) for all-day events */
  endDate: string
  endTime: string
  location: string
  description: string
  color: string
  repeat: PlannerRecurrence | null
}

/** Payload for the backend (EventInput without exdates). */
export interface PlannerEventPayload {
  title: string
  allDay: boolean
  start: string
  end: string
  location: string
  description: string
  color: string | null
  repeat: PlannerRecurrence | null
}

export interface TodoQuickAddValue {
  text: string
  /** YYYY-MM-DD */
  due: string
  /** Target list (slug) */
  list: string
}
