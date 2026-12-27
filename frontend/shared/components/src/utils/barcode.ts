import type { BarcodeType } from '../types'

export interface BarcodeTypeInfo {
  type: BarcodeType
  name: string
  twoDimensional: boolean
  example: string
  /** Client-side input check; the encoder validates again. */
  pattern?: RegExp
}

export const BARCODE_TYPES: readonly BarcodeTypeInfo[] = [
  { type: 'qrcode', name: 'QR Code', twoDimensional: true, example: 'https://example.com' },
  { type: 'datamatrix', name: 'Data Matrix', twoDimensional: true, example: 'SN-2026-000815' },
  { type: 'azteccode', name: 'Aztec', twoDimensional: true, example: 'TICKET-4711' },
  { type: 'pdf417', name: 'PDF417', twoDimensional: true, example: 'Lot 42 / Batch 7' },
  { type: 'code128', name: 'Code 128', twoDimensional: false, example: 'DEV-001-ZH' },
  { type: 'code39', name: 'Code 39', twoDimensional: false, example: 'PART-123', pattern: /^[0-9A-Z \-.$/+%]+$/ },
  { type: 'ean13', name: 'EAN-13', twoDimensional: false, example: '7612345678900', pattern: /^\d{12,13}$/ },
  { type: 'ean8', name: 'EAN-8', twoDimensional: false, example: '96385074', pattern: /^\d{7,8}$/ },
  { type: 'upca', name: 'UPC-A', twoDimensional: false, example: '036000291452', pattern: /^\d{11,12}$/ },
  { type: 'interleaved2of5', name: 'Interleaved 2 of 5', twoDimensional: false, example: '00123456', pattern: /^(\d\d)+$/ },
]

export const MAX_BARCODE_TEXT = 1024

export interface BarcodeRenderOptions {
  type: BarcodeType
  text: string
  scale: number
  color: string
  background: string
  includeText: boolean
}

const hex = (c: string) => c.replace('#', '').slice(0, 6)

/** Renders a barcode to an SVG string. Loads the encoder lazily (~1 MB). */
export async function renderBarcodeSvg(opts: BarcodeRenderOptions): Promise<string> {
  const info = BARCODE_TYPES.find((t) => t.type === opts.type)
  if (!info) throw new Error(`Unsupported barcode type: ${opts.type}`)
  if (!opts.text) throw new Error('Text is empty')
  if (opts.text.length > MAX_BARCODE_TEXT) throw new Error(`Text exceeds ${MAX_BARCODE_TEXT} characters`)
  if (info.pattern && !info.pattern.test(opts.text)) throw new Error(`Invalid input for ${info.name}`)

  const { toSVG } = await import('bwip-js/generic')
  return toSVG({
    bcid: opts.type,
    text: opts.text,
    scale: opts.scale,
    // bwip-js rejects explicit undefined values, so only set height for 1D codes
    ...(info.twoDimensional ? {} : { height: 14 }),
    includetext: !info.twoDimensional && opts.includeText,
    textxalign: 'center',
    barcolor: hex(opts.color),
    textcolor: hex(opts.color),
    backgroundcolor: hex(opts.background),
    paddingwidth: 4,
    paddingheight: 4,
  })
}

/** Encodes an SVG string as data URL. Rendering via <img> prevents script execution. */
export function svgToDataUrl(svg: string): string {
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
}
