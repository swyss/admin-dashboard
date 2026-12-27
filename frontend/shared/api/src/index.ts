// -----------------------------------------------------------------------------
// @app/api - TypeScript types generated from the Python backend (OpenAPI).
// Regenerate after backend model changes: `python admin.py api`
// -----------------------------------------------------------------------------
import type { components, paths } from './schema'

export type { components, paths }
type Schemas = components['schemas']

export const API_PREFIX = '/api/v1'
export const TELEMETRY_EVENT = 'telemetry'

// Auth
export type User = Schemas['User']
export type Role = User['role']
export type LoginRequest = Schemas['LoginRequest']
export type ApiError = Schemas['ApiErrorResponse']

// Dashboard
export type Device = Schemas['Device']
export type DeviceStatus = Device['status']
export type Alarm = Schemas['Alarm']
export type AlarmSeverity = Alarm['severity']
export type Kpi = Schemas['Kpi']
export type ActivityDay = Schemas['ActivityDay']
export type Telemetry = Schemas['Telemetry']
export type TelemetryPoint = Schemas['TelemetryPoint']
export type Health = Schemas['Health']

// Home
export type HomeStatus = Schemas['HomeStatus']
export type Calendar = Schemas['Calendar']
export type CalendarEvent = Schemas['CalendarEvent']
export type TodoListInfo = Schemas['TodoListInfo']
export type TodoItem = Schemas['TodoItem']
export type TodoStatus = TodoItem['status']
export type TodoCreate = Schemas['TodoCreate']
export type TodoUpdate = Schemas['TodoUpdate']
export type Weather = Schemas['Weather']
export type ForecastEntry = Schemas['ForecastEntry']
export type WeatherCondition = NonNullable<Weather['condition']>
export type Plant = Schemas['Plant']
export type PlantCreate = Schemas['PlantCreate']
export type PlantUpdate = Schemas['PlantUpdate']
export type PlantHealth = Plant['health']
export type PlantSensor = Schemas['PlantSensor']
export type CareAction = Schemas['CareAction']

// Users
export type UserAccount = Schemas['UserAccount']
export type UserCreate = Schemas['UserCreate']
export type UserUpdate = Schemas['UserUpdate']
export type PasswordChange = Schemas['PasswordChange']
export type Permission = Schemas['Permission']

// Weather
export type WeatherReport = Schemas['WeatherReport']
export type CurrentWeather = Schemas['CurrentWeather']
export type HourlyPoint = Schemas['HourlyPoint']
export type DailyPoint = Schemas['DailyPoint']
export type AirQuality = Schemas['AirQuality']
export type WeatherWarning = Schemas['WeatherWarning']
export type SourceStatus = Schemas['SourceStatus']
export type GeoLocation = Schemas['GeoLocation']
export type StationObservation = Schemas['StationObservation']
export type ProviderForecast = Schemas['ProviderForecast']

// Network and system
export type NetworkOverview = Schemas['NetworkOverview']
export type SystemOverview = Schemas['SystemOverview']
export type DatastoreStat = Schemas['DatastoreStat']

// Home automation
export type AutomationDevice = Schemas['AutomationDevice']
export type AutomationStatus = AutomationDevice['status']
export type DeviceKind = AutomationDevice['kind']
export type DeviceCreate = Schemas['DeviceCreate']
export type DeviceUpdate = Schemas['DeviceUpdate']
export type DeviceControl = Schemas['DeviceControl']
export type DeviceAction = Schemas['DeviceActionRequest']['action']
export type DeviceEvent = Schemas['DeviceEvent']
export type DeviceSummary = Schemas['DeviceSummary']
export type ConfigField = Schemas['ConfigField']
export type PairingSession = Schemas['PairingSession']

// Relationship
export type RelationshipOverview = Schemas['RelationshipOverview']
export type RelationshipProfile = Schemas['Profile']
export type ImportantDate = Schemas['ImportantDate']
export type DateInput = Schemas['DateBase']
export type Note = Schemas['Note']
export type Idea = Schemas['Idea']
export type Expense = Schemas['Expense']
export type ExpenseInput = Schemas['ExpenseBase']
export type MoodEntry = Schemas['MoodEntry']

// Git-backed apps
export type RepoStatus = Schemas['RepoStatus']
export type Commit = Schemas['Commit']
export type NoteMeta = Schemas['NoteMeta']
export type NoteFile = Schemas['NoteFile']
export type NoteCreate = Schemas['NoteCreate']
export type NoteSave = Schemas['NoteSave']
export type NoteVersion = Schemas['NoteVersion']
export type TaskList = Schemas['TaskList']
export type TaskItem = Schemas['TaskItem']
export type TaskCreate = Schemas['TaskCreate']
export type TaskUpdate = Schemas['TaskUpdate']
export type LedgerEntry = Schemas['LedgerEntry']
export type LedgerEntryInput = Schemas['LedgerEntryInput']
export type LedgerMonth = Schemas['LedgerMonth']
export type LedgerYear = Schemas['LedgerYear']
export type ProcessState = Schemas['ProcessState']
export type ProcessLoop = Schemas['Loop']
export type ProcessCommand = Schemas['CommandRequest']['command']
export type LoopUpdate = Schemas['LoopUpdate']
export type SettingsState = Schemas['SettingsState']
export type SettingField = Schemas['SettingField']
export type SettingsSection = Schemas['SettingsSection']
export type SettingsUpdate = Schemas['SettingsUpdate']
export type SettingsEvent = Schemas['SettingsEvent']
export type IntegrationStatus = Schemas['IntegrationStatus']
export type SmartHomeState = Schemas['SmartHomeState']
export type SmartDevice = Schemas['SmartDevice']
export type SmartDeviceState = Schemas['SmartDeviceState']
export type SmartRoom = Schemas['SmartRoom']
export type SmartScene = Schemas['SmartScene']
export type ConnectorStatus = Schemas['ConnectorStatus']
export type SmartActivity = Schemas['Activity']
export type SmartCommand = Schemas['Command']
export type SmartRoomCommand = Schemas['RoomCommand']
export type BridgeCandidate = Schemas['BridgeCandidate']
export type PairResult = Schemas['PairResult']
export type OAuthStartResult = Schemas['OAuthStartResult']
export type CalendarAgenda = Schemas['Agenda']
export type CalendarOccurrence = Schemas['Occurrence']
export type CalendarTodoItem = Schemas['CalendarTodo']
export type CalendarSourceInfo = Schemas['CalendarSource']
export type CalendarEventData = Schemas['Appointment']
export type CalendarEventInput = Schemas['EventInput']
export type CalendarRecurrence = Schemas['Recurrence']
export type ComponentDefaults = Record<string, Record<string, boolean | number | string>>

/** Runtime guard for the API error envelope. */
export function isApiError(value: unknown): value is ApiError {
  const error = (value as { error?: { code?: unknown; message?: unknown } } | null)?.error
  return typeof error?.code === 'string' && typeof error.message === 'string'
}

/** Minimal runtime check for SSE telemetry payloads (untrusted network input). */
export function isTelemetry(value: unknown): value is Telemetry {
  const v = value as Partial<Telemetry> | null
  return (
    typeof v === 'object' &&
    v !== null &&
    typeof v.ts === 'number' &&
    typeof v.pvPowerKw === 'number' &&
    typeof v.socPct === 'number' &&
    Array.isArray(v.cellVoltages)
  )
}
