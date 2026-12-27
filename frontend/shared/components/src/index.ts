// -----------------------------------------------------------------------------
// @app/components - custom components for operations, data visualisation,
// home, weather, network, system, relationship, home automation, documents, process, smart home and calendar
// -----------------------------------------------------------------------------
import type { App, Component } from 'vue'
import ActivityGrid from './components/ActivityGrid.vue'
import AirQualityCard from './components/AirQualityCard.vue'
import AirQualityIndex from './components/AirQualityIndex.vue'
import AlarmList from './components/AlarmList.vue'
import AuditTimeline from './components/AuditTimeline.vue'
import BarcodeView from './components/BarcodeView.vue'
import Barometer from './components/Barometer.vue'
import BatchProgress from './components/BatchProgress.vue'
import BatteryIndicator from './components/BatteryIndicator.vue'
import BridgePairing from './components/BridgePairing.vue'
import BucketList from './components/BucketList.vue'
import CalendarView from './components/CalendarView.vue'
import CategoryBreakdown from './components/CategoryBreakdown.vue'
import CircularRangeSlider from './components/CircularRangeSlider.vue'
import CodeStudio from './components/CodeStudio.vue'
import ColorWheel from './components/ColorWheel.vue'
import CommitHistory from './components/CommitHistory.vue'
import ConnectionCard from './components/ConnectionCard.vue'
import ConnectionStateBar from './components/ConnectionStateBar.vue'
import ControlValve from './components/ControlValve.vue'
import ConveyorBelt from './components/ConveyorBelt.vue'
import CoreLoadGrid from './components/CoreLoadGrid.vue'
import DailyForecast from './components/DailyForecast.vue'
import DatastoreStatus from './components/DatastoreStatus.vue'
import DateCountdownList from './components/DateCountdownList.vue'
import DeviceConfigForm from './components/DeviceConfigForm.vue'
import DeviceStatusChip from './components/DeviceStatusChip.vue'
import DeviceTile from './components/DeviceTile.vue'
import DeviceTree from './components/DeviceTree.vue'
import DigitalDigit from './components/DigitalDigit.vue'
import DiskUsageList from './components/DiskUsageList.vue'
import DueTodoList from './components/DueTodoList.vue'
import EnergyFlow from './components/EnergyFlow.vue'
import EntityTile from './components/EntityTile.vue'
import EventCard from './components/EventCard.vue'
import EventEditor from './components/EventEditor.vue'
import ExpenseSplit from './components/ExpenseSplit.vue'
import FileTree from './components/FileTree.vue'
import FlowMeter from './components/FlowMeter.vue'
import ForecastComparison from './components/ForecastComparison.vue'
import FreshnessIndicator from './components/FreshnessIndicator.vue'
import HeatExchanger from './components/HeatExchanger.vue'
import HourlyForecast from './components/HourlyForecast.vue'
import InterfaceList from './components/InterfaceList.vue'
import InterlockList from './components/InterlockList.vue'
import KpiTile from './components/KpiTile.vue'
import LedgerTable from './components/LedgerTable.vue'
import LightControl from './components/LightControl.vue'
import LinearGauge from './components/LinearGauge.vue'
import LocationSearch from './components/LocationSearch.vue'
import LockControl from './components/LockControl.vue'
import LogViewer from './components/LogViewer.vue'
import MarkdownEditor from './components/MarkdownEditor.vue'
import MarkdownView from './components/MarkdownView.vue'
import MatrixHeatmap from './components/MatrixHeatmap.vue'
import MemoryBar from './components/MemoryBar.vue'
import MiniCalendar from './components/MiniCalendar.vue'
import MixerTank from './components/MixerTank.vue'
import MonthSwitcher from './components/MonthSwitcher.vue'
import MoodTracker from './components/MoodTracker.vue'
import MotorDrive from './components/MotorDrive.vue'
import NetworkGraph from './components/NetworkGraph.vue'
import NoteBoard from './components/NoteBoard.vue'
import PairingPanel from './components/PairingPanel.vue'
import PermissionMatrix from './components/PermissionMatrix.vue'
import PidFaceplate from './components/PidFaceplate.vue'
import PipeSegment from './components/PipeSegment.vue'
import PlannerAgenda from './components/PlannerAgenda.vue'
import PlannerCalendar from './components/PlannerCalendar.vue'
import PlannerMonth from './components/PlannerMonth.vue'
import PlannerTimeGrid from './components/PlannerTimeGrid.vue'
import PlantCard from './components/PlantCard.vue'
import PollenForecast from './components/PollenForecast.vue'
import PortTable from './components/PortTable.vue'
import PrecipitationChart from './components/PrecipitationChart.vue'
import PresenceList from './components/PresenceList.vue'
import PriceForecast from './components/PriceForecast.vue'
import ProbeList from './components/ProbeList.vue'
import ProcessSymbol from './components/ProcessSymbol.vue'
import ProcessTable from './components/ProcessTable.vue'
import PropertyList from './components/PropertyList.vue'
import RadialGauge from './components/RadialGauge.vue'
import RealtimeTrend from './components/RealtimeTrend.vue'
import RecurrencePicker from './components/RecurrencePicker.vue'
import RepoStatusCard from './components/RepoStatusCard.vue'
import RoomCard from './components/RoomCard.vue'
import RotaryKnob from './components/RotaryKnob.vue'
import SankeyDiagram from './components/SankeyDiagram.vue'
import SceneGrid from './components/SceneGrid.vue'
import SequenceSteps from './components/SequenceSteps.vue'
import SetpointControl from './components/SetpointControl.vue'
import ShadeControl from './components/ShadeControl.vue'
import SiloLevel from './components/SiloLevel.vue'
import SourceStatusList from './components/SourceStatusList.vue'
import Sparkline from './components/Sparkline.vue'
import StackLight from './components/StackLight.vue'
import StateOfCharge from './components/StateOfCharge.vue'
import StatusHistoryBar from './components/StatusHistoryBar.vue'
import StatusLed from './components/StatusLed.vue'
import SunTimes from './components/SunTimes.vue'
import TagCloud from './components/TagCloud.vue'
import TankLevel from './components/TankLevel.vue'
import TaskListEditor from './components/TaskListEditor.vue'
import TemperatureChart from './components/TemperatureChart.vue'
import TextDiff from './components/TextDiff.vue'
import ThermometerGauge from './components/ThermometerGauge.vue'
import ThermostatControl from './components/ThermostatControl.vue'
import ThermostatDial from './components/ThermostatDial.vue'
import ThroughputChart from './components/ThroughputChart.vue'
import TimeSeriesChart from './components/TimeSeriesChart.vue'
import TodoList from './components/TodoList.vue'
import TodoQuickAdd from './components/TodoQuickAdd.vue'
import TogetherCounter from './components/TogetherCounter.vue'
import UvIndexMeter from './components/UvIndexMeter.vue'
import VendorBadge from './components/VendorBadge.vue'
import WasteSchedule from './components/WasteSchedule.vue'
import WeatherCard from './components/WeatherCard.vue'
import WeatherIcon from './components/WeatherIcon.vue'
import WeatherNow from './components/WeatherNow.vue'
import WeatherWarnings from './components/WeatherWarnings.vue'
import WindCompass from './components/WindCompass.vue'

export {
  ActivityGrid,
  AirQualityCard,
  AirQualityIndex,
  AlarmList,
  AuditTimeline,
  BarcodeView,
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
  UvIndexMeter,
  VendorBadge,
  WasteSchedule,
  WeatherCard,
  WeatherIcon,
  WeatherNow,
  WeatherWarnings,
  WindCompass,
}

export { useRollingBuffer } from './composables/useRollingBuffer'
export { BARCODE_TYPES } from './utils/barcode'
export { COLOR_SCALES, type ColorScaleName } from './utils/color'
export { aqiBand, moonAge, pollenLevel, pressureTendency, uvCategory } from './utils/environment'
export { formatBitRate, formatBytes, formatDuration, formatTime } from './utils/format'
export { applyComponentDefaults, builtInDefault, configurableProps, type ComponentDefaultMap } from './utils/defaults'
export { addDays, dayKey, startOfDay } from './utils/calendar-grid'
export { renderMarkdown } from './utils/markdown'
export {
  describeRecurrence,
  draftFromEvent,
  draftToPayload,
  groupTodos,
  newDraft,
  parseMoment,
  planRange,
  toOffsetIso,
  validateDraft,
  PLANNER_LABELS_EN,
  RECURRENCE_LABELS_EN,
  WEEKDAYS,
  type DraftError,
  type PlannerLabels,
  type RecurrenceLabels,
  type RecurrencePickerLabels,
} from './utils/planner'
export { KIND_ICONS, VENDOR_NAMES, hexToHsv, hsvToHex, kelvinToHex } from './utils/smarthome'
export { diffLines, monthKey, parseTaskInput, shiftMonth } from './utils/text'
export { weatherIconName } from './utils/weather'
export * from './types'

/** All components by name (global registration, component defaults) */
export const components: Record<string, Component> = {
  ActivityGrid,
  AirQualityCard,
  AirQualityIndex,
  AlarmList,
  AuditTimeline,
  BarcodeView,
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
  UvIndexMeter,
  VendorBadge,
  WasteSchedule,
  WeatherCard,
  WeatherIcon,
  WeatherNow,
  WeatherWarnings,
  WindCompass,
}

/** Optional global registration: app.use(AppComponents) */
export default {
  install(app: App): void {
    for (const [name, component] of Object.entries(components)) app.component(name, component)
  },
}
