import { readdirSync, readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { toKebab } from '../src/catalog/types'

// -----------------------------------------------------------------------------
// Guarantees that the showcase covers every public Vuetify component. When a
// Vuetify update adds a component, this test fails until a demo exists.
// -----------------------------------------------------------------------------
const require = createRequire(import.meta.url)
const vuetifyDir = dirname(require.resolve('vuetify/package.json'))
const tags = Object.keys(JSON.parse(readFileSync(join(vuetifyDir, 'dist/json/tags.json'), 'utf8')) as Record<string, unknown>)

/** Internal building blocks that are not meant to be used on their own. */
const EXCLUDED: Record<string, string> = {
  VApp: 'application root, exists once in the shell',
  VMain: 'used inside layout demos via v-main',
  VLayout: 'used inside layout demos via v-layout',
  VClassIcon: 'internal icon renderer',
  VComponentIcon: 'internal icon renderer',
  VLigatureIcon: 'internal icon renderer',
  VSvgIcon: 'internal icon renderer',
  VDataTableFooter: 'internal part of VDataTable',
  VDataTableHeaders: 'internal part of VDataTable',
  VDataTableRow: 'internal part of VDataTable',
  VDataTableRows: 'internal part of VDataTable',
  VDatePickerControls: 'internal part of VDatePicker',
  VDatePickerHeader: 'internal part of VDatePicker',
  VDatePickerMonth: 'internal part of VDatePicker',
  VDatePickerMonths: 'internal part of VDatePicker',
  VDatePickerYears: 'internal part of VDatePicker',
  VTimePickerClock: 'internal part of VTimePicker',
  VTimePickerControls: 'internal part of VTimePicker',
  VPicker: 'base component of all pickers',
  VPickerTitle: 'base component of all pickers',
  VPieSegment: 'internal part of VPie',
  VPieTooltip: 'internal part of VPie',
  VSparklineTooltip: 'internal part of VSparkline',
  VHeatmapCell: 'internal part of VHeatmap',
  VHeatmapLegend: 'internal part of VHeatmap',
  VHeatmapLegendCell: 'internal part of VHeatmap',
  VTreeviewGroup: 'internal part of VTreeview',
  VTreeviewItem: 'internal part of VTreeview',
  VFileUploadDropzone: 'internal part of VFileUpload',
  VFileUploadItem: 'internal part of VFileUpload',
  VFileUploadList: 'internal part of VFileUpload',
  VCommandPaletteItem: 'internal part of VCommandPalette',
  VVideoControls: 'internal part of VVideo',
  VAudioControls: 'internal part of VAudio',
  VAudioWaveform: 'internal part of VAudio',
}

const demoDir = join(import.meta.dirname, '../src/demos/vuetify')
const sources = readdirSync(demoDir)
  .filter((f) => f.endsWith('.vue'))
  .map((f) => readFileSync(join(demoDir, f), 'utf8'))
  .join('\n')

describe('Vuetify coverage', () => {
  it('has metadata for a reasonable number of components', () => {
    expect(tags.length).toBeGreaterThan(150)
  })

  it.each(tags.filter((t) => !(t in EXCLUDED)))('%s is used in a demo', (tag) => {
    const kebab = toKebab(tag)
    const used = new RegExp(`(<|')${kebab}(?=[\\s>/'])`).test(sources) || sources.includes(`<${tag}`)
    expect(used, `${tag} (${kebab}) has no demo`).toBe(true)
  })

  it('does not exclude components that no longer exist', () => {
    expect(Object.keys(EXCLUDED).filter((t) => !tags.includes(t))).toEqual([])
  })
})
