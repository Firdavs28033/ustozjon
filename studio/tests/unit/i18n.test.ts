import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

type Tree = { [k: string]: string | Tree }

function keys(tree: Tree, prefix = ''): string[] {
  return Object.entries(tree).flatMap(([k, v]) => (typeof v === 'string' ? [`${prefix}${k}`] : keys(v, `${prefix}${k}.`)))
}

const load = (l: string): Tree => JSON.parse(readFileSync(new URL(`../../i18n/locales/${l}.json`, import.meta.url), 'utf8'))

describe('i18n catalogs (AC1-6)', () => {
  const uz = load('uz')
  const ru = load('ru')

  it('uz and ru have identical keys', () => {
    expect(keys(uz).sort()).toEqual(keys(ru).sort())
  })

  it('no empty translations', () => {
    for (const [name, tree] of [['uz', uz], ['ru', ru]] as const) {
      for (const k of keys(tree)) {
        const value = k.split('.').reduce<string | Tree>((node, part) => (node as Tree)[part]!, tree)
        expect(String(value).trim(), `${name}:${k}`).not.toBe('')
      }
    }
  })

  it('placeholders match between locales', () => {
    const vars = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort().join(',')
    for (const k of keys(uz)) {
      const get = (t: Tree) => k.split('.').reduce<string | Tree>((n, p) => (n as Tree)[p]!, t) as string
      expect(vars(get(ru)), k).toBe(vars(get(uz)))
    }
  })

  it('every backend error code shown to users has a message in both locales', () => {
    const codes = ['invalid_credentials', 'otp_invalid', 'account_locked', 'rate_limited', 'consent_required', 'account_exists', 'username_or_display_name_taken', 'validation_error', 'generic']
    for (const code of codes) {
      expect((uz.errors as Tree)[code], `uz ${code}`).toBeTruthy()
      expect((ru.errors as Tree)[code], `ru ${code}`).toBeTruthy()
    }
  })
})
