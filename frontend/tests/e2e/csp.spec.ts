import { expect, test, type Page } from '@playwright/test'
import uz from '../../i18n/locales/uz.json' with { type: 'json' }
import ru from '../../i18n/locales/ru.json' with { type: 'json' }

// Content-Security-Policy regression tests for both Nuxt apps (docs/security/CSP.md, F-03).
// Each page must: send a nonce-based CSP without 'unsafe-eval', hydrate with zero CSP violations, and refuse an
// injected inline script that has no nonce.
const STUDIO = process.env.E2E_STUDIO_URL ?? 'http://localhost:3001'

async function collectViolations(page: Page): Promise<() => Promise<string[]>> {
  await page.addInitScript(() => {
    const w = window as unknown as { __cspViolations: string[] }
    w.__cspViolations = []
    document.addEventListener('securitypolicyviolation', (e) => {
      w.__cspViolations.push(`${e.violatedDirective} ${e.blockedURI}`)
    })
  })
  return () => page.evaluate(() => (window as unknown as { __cspViolations: string[] }).__cspViolations)
}

function assertPolicy(header: string | undefined) {
  expect(header, 'Content-Security-Policy header').toBeTruthy()
  expect(header).toMatch(/script-src 'self' 'nonce-[A-Za-z0-9+/=_-]{16,}'/)
  expect(header).not.toContain('unsafe-eval')
  expect(header).toContain("object-src 'none'")
  expect(header).toContain("frame-ancestors 'none'")
  expect(header).toContain("base-uri 'none'")
}

const pages = [
  { name: 'student app home (uz)', url: '/', heading: uz.home.title },
  { name: 'student app home (ru)', url: '/ru', heading: ru.home.title },
  { name: 'parent sign-in (uz)', url: '/login', heading: null },
  { name: 'child login (ru)', url: '/ru/child-login', heading: null },
  { name: 'Studio sign-in (uz)', url: `${STUDIO}/`, heading: null },
  { name: 'Studio sign-in (ru)', url: `${STUDIO}/ru`, heading: null },
]

for (const p of pages) {
  test(`CSP: ${p.name} hydrates with no violations`, async ({ page }) => {
    const violations = await collectViolations(page)
    const response = await page.goto(p.url)
    assertPolicy(response?.headers()['content-security-policy'])
    if (p.heading) await expect(page.getByRole('heading', { level: 1 })).toHaveText(p.heading)
    await page.waitForLoadState('networkidle')
    expect(await violations()).toEqual([])
  })
}

test('CSP: a new nonce is issued for every response', async ({ request }) => {
  const a = (await request.get('/')).headers()['content-security-policy']
  const b = (await request.get('/')).headers()['content-security-policy']
  expect(a).not.toEqual(b)
})

test('CSP: injected inline script and inline handler are blocked', async ({ page }) => {
  const violations = await collectViolations(page)
  await page.goto('/')
  await page.waitForLoadState('networkidle')
  const executed = await page.evaluate(() => {
    const w = window as unknown as { __injected?: boolean }
    const s = document.createElement('script')
    s.textContent = 'window.__injected = true'
    document.body.appendChild(s)
    const img = document.createElement('img')
    img.setAttribute('onerror', 'window.__injected = true')
    img.src = 'data:,'
    document.body.appendChild(img)
    return w.__injected === true
  })
  expect(executed).toBe(false)
  await expect.poll(async () => (await violations()).length).toBeGreaterThan(0)
})

test('CSP: language switch works client-side under the policy (uz -> ru)', async ({ page }) => {
  const violations = await collectViolations(page)
  await page.goto('/')
  await page.getByTestId('lang-ru').click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(ru.home.title)
  expect(await violations()).toEqual([])
})
