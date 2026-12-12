/**
 * Ustozjon design tokens (OD-21 approved palette, docs/DESIGN_SYSTEM.md §2).
 * Single source of truth: tokens.css must mirror these values (checked by tests).
 */
export const color = {
  brand: '#5B36C9',
  brandHover: '#4B29B0',
  ink: '#211B3D',
  inkMuted: '#514B68',
  canvas: '#F7F5FF',
  surface: '#FFFFFF',
  border: '#DAD4EC',
  borderControl: '#857DA0',
  borderControlHover: '#6E6790',
  textPlaceholder: '#514B68',
  focusRing: '#5B36C9',
  surfaceViolet: '#EDE6FF',
  surfaceSky: '#E6F4FF',
  success: '#146443',
  warning: '#805200',
  danger: '#A42536',
  accentGold: '#FFCA53',
  accentSky: '#8CCEFF',
  accentLilac: '#BB9CFF',
  onBrand: '#FFFFFF',
} as const

export type ColorToken = keyof typeof color

export const radius = { input: '12px', card: '18px', pill: '999px' } as const
export const space = [4, 8, 12, 16, 24, 32] as const
export const touchTarget = { child: '48px', adult: '44px' } as const
export const fontFamily = "'Nunito', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"

function channel(c: number): number {
  const s = c / 255
  return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4
}

export function luminance(hex: string): number {
  const v = hex.replace('#', '')
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(v.slice(i, i + 2), 16))
  return 0.2126 * channel(r!) + 0.7152 * channel(g!) + 0.0722 * channel(b!)
}

/** WCAG 2.x contrast ratio. */
export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi! + 0.05) / (lo! + 0.05)
}

/**
 * Every foreground/background pair the UI uses for controls in any state (AC1-10).
 * min: 4.5 for text, 3 for non-text boundaries and focus indicators.
 */
export const requiredPairs: Array<{ name: string; fg: ColorToken; bg: ColorToken; min: number }> = [
  { name: 'button.primary text', fg: 'onBrand', bg: 'brand', min: 4.5 },
  { name: 'button.primary:hover text', fg: 'onBrand', bg: 'brandHover', min: 4.5 },
  { name: 'body text on canvas', fg: 'ink', bg: 'canvas', min: 4.5 },
  { name: 'body text on surface', fg: 'ink', bg: 'surface', min: 4.5 },
  { name: 'muted text on canvas', fg: 'inkMuted', bg: 'canvas', min: 4.5 },
  { name: 'muted text on violet', fg: 'inkMuted', bg: 'surfaceViolet', min: 4.5 },
  { name: 'muted text on sky', fg: 'inkMuted', bg: 'surfaceSky', min: 4.5 },
  { name: 'placeholder on surface', fg: 'textPlaceholder', bg: 'surface', min: 4.5 },
  { name: 'placeholder on canvas', fg: 'textPlaceholder', bg: 'canvas', min: 4.5 },
  { name: 'input border on surface', fg: 'borderControl', bg: 'surface', min: 3 },
  { name: 'input border on canvas', fg: 'borderControl', bg: 'canvas', min: 3 },
  { name: 'input border on violet', fg: 'borderControl', bg: 'surfaceViolet', min: 3 },
  { name: 'input border:hover on surface', fg: 'borderControlHover', bg: 'surface', min: 3 },
  { name: 'focus ring on surface', fg: 'focusRing', bg: 'surface', min: 3 },
  { name: 'focus ring on canvas', fg: 'focusRing', bg: 'canvas', min: 3 },
  { name: 'link/secondary button text on surface', fg: 'brand', bg: 'surface', min: 4.5 },
  { name: 'success text on surface', fg: 'success', bg: 'surface', min: 4.5 },
  { name: 'warning text on surface', fg: 'warning', bg: 'surface', min: 4.5 },
  { name: 'danger text on surface', fg: 'danger', bg: 'surface', min: 4.5 },
  { name: 'text on gold reward fill', fg: 'ink', bg: 'accentGold', min: 4.5 },
  { name: 'text on sky accent fill', fg: 'ink', bg: 'accentSky', min: 4.5 },
  { name: 'text on lilac accent fill', fg: 'ink', bg: 'accentLilac', min: 4.5 },
]

/** Kebab-case CSS custom property name for a token, e.g. borderControl -> --uz-color-border-control. */
export function cssVar(token: ColorToken): string {
  return `--uz-color-${token.replace(/[A-Z]/g, (m) => `-${m.toLowerCase()}`)}`
}
