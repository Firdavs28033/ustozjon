import { describe, expect, it } from 'vitest'
import { addNonce, buildCsp, cspOptionsFromConfig, generateNonce } from './csp'

function directives(policy: string): Map<string, string[]> {
  return new Map(
    policy.split(';').map((part) => {
      const [name, ...values] = part.trim().split(/\s+/)
      return [name as string, values]
    }),
  )
}

describe('buildCsp', () => {
  const nonce = generateNonce()
  const policy = buildCsp({ nonce })
  const d = directives(policy)

  it('never allows eval or unrestricted inline scripts', () => {
    expect(policy).not.toContain('unsafe-eval')
    expect(d.get('script-src')).toEqual(["'self'", `'nonce-${nonce}'`])
    expect(d.get('script-src-attr')).toEqual(["'none'"])
    expect(policy).not.toContain('strict-dynamic')
  })

  it('has no wildcard or third-party sources', () => {
    for (const values of d.values()) {
      for (const v of values) {
        expect(v).not.toBe('*')
        expect(v).not.toMatch(/^https?:/)
      }
    }
  })

  it('locks down plugins, framing, base and forms', () => {
    expect(d.get('object-src')).toEqual(["'none'"])
    expect(d.get('frame-ancestors')).toEqual(["'none'"])
    expect(d.get('base-uri')).toEqual(["'none'"])
    expect(d.get('form-action')).toEqual(["'self'"])
    expect(d.get('default-src')).toEqual(["'self'"])
  })

  it('accepts explicit https/wss origins only', () => {
    const p = buildCsp({ nonce, connectSrc: ['https://api.example.test', 'wss://ws.example.test:8443'] })
    expect(directives(p).get('connect-src')).toEqual(["'self'", 'https://api.example.test', 'wss://ws.example.test:8443'])
    expect(() => buildCsp({ nonce, connectSrc: ['*'] })).toThrow()
    expect(() => buildCsp({ nonce, connectSrc: ['http://insecure.example.test'] })).toThrow()
    expect(() => buildCsp({ nonce, connectSrc: ["https://a.test 'unsafe-eval'"] })).toThrow()
  })

  it('rejects malformed nonces (header injection)', () => {
    expect(() => buildCsp({ nonce: "abc'; script-src *" })).toThrow()
    expect(() => buildCsp({ nonce: 'short' })).toThrow()
  })

  it('adds upgrade-insecure-requests and report-uri only when asked', () => {
    expect(policy).not.toContain('upgrade-insecure-requests')
    const p = buildCsp(cspOptionsFromConfig(nonce, { upgradeInsecureRequests: 'true', reportUri: '/csp-report' }))
    expect(p).toContain('upgrade-insecure-requests')
    expect(p).toContain('report-uri /csp-report')
  })
})

describe('generateNonce', () => {
  it('is random and at least 128 bits', () => {
    const a = generateNonce()
    const b = generateNonce()
    expect(a).not.toBe(b)
    expect(atob(a).length).toBeGreaterThanOrEqual(16)
  })
})

describe('addNonce', () => {
  const nonce = generateNonce()

  it('adds the nonce to inline and external scripts and module preloads', () => {
    const html =
      '<script>window.__NUXT__={}</script><script type="module" src="/_nuxt/a.js" crossorigin></script>' +
      '<script type="application/json" id="__NUXT_DATA__">[]</script><link rel="modulepreload" as="script" href="/_nuxt/b.js">' +
      '<link rel="stylesheet" href="/_nuxt/c.css">'
    const out = addNonce(html, nonce)
    expect(out.match(new RegExp(`nonce="${nonce.replace(/[+/]/g, '\\$&')}"`, 'g'))?.length).toBe(4)
    expect(out).toContain('<link rel="stylesheet" href="/_nuxt/c.css">')
  })

  it('is idempotent and leaves look-alike tags alone', () => {
    const once = addNonce('<script>1</script><scripted-thing></scripted-thing>', nonce)
    expect(addNonce(once, nonce)).toBe(once)
    expect(once).toContain('<scripted-thing>')
  })
})
