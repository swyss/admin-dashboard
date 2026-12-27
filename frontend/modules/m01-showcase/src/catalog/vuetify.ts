import type { Component } from 'vue'
import { toKebab, type CatalogEntry } from './types'

// -----------------------------------------------------------------------------
// Demo files are discovered automatically: src/demos/vuetify/<Name>.vue
// The category map below groups them; a test asserts that every public Vuetify
// component appears in at least one demo.
// -----------------------------------------------------------------------------
const demos = import.meta.glob<{ default: Component }>('../demos/vuetify/*.vue')
const sources = import.meta.glob<string>('../demos/vuetify/*.vue', { query: '?raw', import: 'default' })

export const VUETIFY_CATEGORIES: Record<string, readonly string[]> = {
  layout: [
    'VAppBar', 'VNavigationDrawer', 'VLayoutItem', 'VFooter', 'VSystemBar', 'VToolbar', 'VBottomNavigation',
    'VGrid', 'VSheet', 'VDivider', 'VResponsive',
  ],
  containment: [
    'VCard', 'VList', 'VExpansionPanels', 'VItemGroup', 'VWindow', 'VTabs', 'VSlideGroup', 'VBanner', 'VEmptyState',
  ],
  navigation: [
    'VBreadcrumbs', 'VPagination', 'VStepper', 'VStepperVertical', 'VSpeedDial', 'VFab', 'VMenu', 'VNavigationBtn',
    'VCommandPalette',
  ],
  forms: [
    'VForm', 'VTextField', 'VTextarea', 'VNumberInput', 'VMaskInput', 'VSelect', 'VAutocomplete', 'VCombobox',
    'VCheckbox', 'VCheckboxGroup', 'VRadioGroup', 'VSwitch', 'VSlider', 'VRangeSlider', 'VRating', 'VOtpInput',
    'VFileInput', 'VFileUpload', 'VColorPicker', 'VColorInput', 'VDatePicker', 'VDateInput', 'VDateRangePicker',
    'VMonthPicker', 'VTimePicker', 'VTimeInput', 'VInput', 'VSelectionControl', 'VValidation', 'VConfirmEdit',
  ],
  buttons: ['VBtn', 'VBtnGroup', 'VBtnToggle', 'VIconBtn', 'VSplitBtn', 'VChip', 'VChipGroup', 'VHotkey', 'VKbd'],
  data: [
    'VDataTable', 'VDataTableServer', 'VDataTableVirtual', 'VDataIterator', 'VTable', 'VTreeview', 'VTimeline',
    'VVirtualScroll', 'VInfiniteScroll', 'VSparkline', 'VPie', 'VHeatmap', 'VCalendar', 'VMap', 'VHighlight', 'VCode',
  ],
  feedback: [
    'VAlert', 'VSnackbar', 'VSnackbarQueue', 'VBadge', 'VProgressLinear', 'VProgressCircular', 'VProgress',
    'VLoadingIndicator', 'VSkeletonLoader', 'VTooltip', 'VDialog', 'VBottomSheet', 'VOverlay', 'VPullToRefresh',
  ],
  media: [
    'VImg', 'VAvatar', 'VAvatarGroup', 'VIcon', 'VCarousel', 'VInfiniteCarousel', 'VParallax', 'VVideo', 'VAudio',
    'VMediaProgressBar', 'VMediaVolume',
  ],
  utilities: [
    'VHover', 'VLazy', 'VNoSsr', 'VThemeProvider', 'VDefaultsProvider', 'VLocaleProvider', 'Transitions', 'Directives',
  ],
}

/** Components still in Vuetify Labs (API may change). */
export const VUETIFY_LABS = new Set([
  'VAudio', 'VCheckboxGroup', 'VCommandPalette', 'VDateRangePicker', 'VHeatmap', 'VInfiniteCarousel',
  'VLoadingIndicator', 'VMap', 'VMaskInput', 'VMediaProgressBar', 'VMediaVolume', 'VMonthPicker', 'VNavigationBtn',
  'VPie', 'VSplitBtn', 'VTimeInput', 'VVideo',
])

// API reference pages follow a uniform URL scheme (/en/api/v-btn/).
const DOCS_OVERRIDES: Record<string, string> = {
  VGrid: 'https://vuetifyjs.com/en/components/grids/',
  Transitions: 'https://vuetifyjs.com/en/styles/transitions/',
  Directives: 'https://vuetifyjs.com/en/directives/ripple/',
}

function docsUrl(name: string): string {
  return DOCS_OVERRIDES[name] ?? `https://vuetifyjs.com/en/api/${toKebab(name)}/`
}

export const vuetifyEntries: CatalogEntry[] = Object.entries(VUETIFY_CATEGORIES).flatMap(([category, names]) =>
  names.map((name) => {
    const path = `../demos/vuetify/${name}.vue`
    const load = demos[path]
    const loadSource = sources[path]
    if (!load || !loadSource) throw new Error(`Missing demo for ${name}`)
    return {
      source: 'vuetify' as const,
      name,
      category,
      labs: VUETIFY_LABS.has(name),
      docsUrl: docsUrl(name),
      load: async () => (await load()).default,
      loadSource,
    }
  }),
)
