import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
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

  it('every backend error code has a message in both locales', () => {
    // Source of truth: TITLES in backend/ustozjon/core/errors.py.
    const errorsPy = readFileSync(new URL('../../../backend/ustozjon/core/errors.py', import.meta.url), 'utf8')
    const block = errorsPy.slice(errorsPy.indexOf('TITLES'))
    const codes = [...block.matchAll(/^\s+"(\w+)": _\(/gm)].map((m) => m[1]!)
    expect(codes.length).toBeGreaterThan(15)
    for (const code of [...codes, 'generic', 'weak_pin']) {
      expect((uz.errors as Tree)[code], `uz ${code}`).toBeTruthy()
      expect((ru.errors as Tree)[code], `ru ${code}`).toBeTruthy()
    }
  })

  it('Uzbek text uses the canonical o‘ / g‘ apostrophe (U+2018)', () => {
    for (const k of keys(uz)) {
      const value = k.split('.').reduce<string | Tree>((n, p) => (n as Tree)[p]!, uz) as string
      expect(value, k).not.toMatch(/[OoGg]['ʻ`’]/)
    }
  })

  it('every static key used in app sources exists', () => {
    const root = fileURLToPath(new URL('../../app', import.meta.url))
    const files: string[] = []
    const walk = (dir: string) => {
      for (const name of readdirSync(dir)) {
        const path = join(dir, name)
        if (statSync(path).isDirectory()) walk(path)
        else if (/\.(vue|ts)$/.test(name)) files.push(path)
      }
    }
    walk(root)
    const known = new Set(keys(uz))
    // Any quoted 'namespace.key' literal whose namespace is a catalog section (covers t('a') and t(x ? 'a' : 'b')).
    const namespaces = new Set(Object.keys(uz))
    // Only lines that call a translation function, so permission codes such as 'cms.content.edit' are not matched.
    const used = files.flatMap((f) =>
      readFileSync(f, 'utf8')
        .split('\n')
        .filter((line) => /\b(?:t|tm|te)\(/.test(line))
        .flatMap((line) => [...line.matchAll(/'([a-zA-Z0-9_]+(?:\.[a-zA-Z0-9_]+)+)'/g)])
        .filter((m) => namespaces.has(m[1]!.split('.')[0]!))
        .map((m) => [f, m[1]!]),
    )
    expect(used.length).toBeGreaterThan(50)
    // A key may name a leaf or a whole subtree (tm() lists).
    const exists = (key: string) => known.has(key) || [...known].some((k) => k.startsWith(`${key}.`))
    for (const [file, key] of used) expect(exists(key!), `${key} in ${file}`).toBe(true)
  })
})
