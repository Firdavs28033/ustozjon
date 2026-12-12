import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { color, contrast, cssVar, requiredPairs, type ColorToken } from './tokens'

describe('approved palette (OD-21)', () => {
  it('keeps the owner-approved key colors', () => {
    expect(color.brand).toBe('#5B36C9')
    expect(color.borderControl).toBe('#857DA0')
    expect(color.textPlaceholder).toBe('#514B68')
  })

  it.each(requiredPairs)('$name meets $min:1', ({ fg, bg, min }) => {
    expect(contrast(color[fg], color[bg])).toBeGreaterThanOrEqual(min)
  })

  it('white text on gold is not allowed (documented failure)', () => {
    expect(contrast(color.onBrand, color.accentGold)).toBeLessThan(3)
  })

  it('tokens.css mirrors tokens.ts exactly', () => {
    const css = readFileSync(new URL('./tokens.css', import.meta.url), 'utf8')
    for (const [name, value] of Object.entries(color)) {
      expect(css).toContain(`${cssVar(name as ColorToken)}: ${value};`)
    }
  })
})
