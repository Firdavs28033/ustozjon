import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import uz from '../../i18n/locales/uz.json' with { type: 'json' }
import ru from '../../i18n/locales/ru.json' with { type: 'json' }

// Journey 1 (TEST_STRATEGY): parent signs up with an e-mail code (local Mailpit sink), consents, creates a child;
// the child logs in with username + PIN.
// All data is synthetic.
const MAILPIT = process.env.E2E_MAILPIT_URL ?? 'http://localhost:8025'

async function latestCode(request: APIRequestContext, email: string): Promise<string> {
  for (let i = 0; i < 20; i++) {
    const res = await request.get(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(email)}`)
    const body = await res.json()
    const id = body.messages?.[0]?.ID
    if (id) {
      const msg = await (await request.get(`${MAILPIT}/api/v1/message/${id}`)).json()
      const match = /\b(\d{6})\b/.exec(msg.Text)
      if (match) return match[1]!
    }
    await new Promise((r) => setTimeout(r, 500))
  }
  throw new Error('Sign-in code not delivered to the local mail sink')
}

/** Passwordless sign-up with an e-mail code (ADR-0012), ending in the parent cabinet. */
async function signUpWithEmail(page: Page, request: APIRequestContext, msg: typeof uz, email: string) {
  await page.getByTestId('auth-email').click()
  await page.getByLabel(msg.auth.email).fill(email)
  await page.getByRole('button', { name: msg.auth.sendCode }).click()
  await page.getByLabel(msg.auth.code).fill(await latestCode(request, email))
  await page.getByRole('button', { name: msg.auth.continue }).click()
  await page.getByLabel(msg.auth.fullName).fill('Test Parent')
  await page.getByRole('button', { name: msg.auth.createAccount }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.parent.title)
}

test('Uzbek (Latin) is the default language', async ({ page }) => {
  await page.goto('/')
  await expect(page.locator('html')).toHaveAttribute('lang', /^uz/)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(uz.home.title)
  await expect(page.getByTestId('lang-uz')).toHaveText('O‘zbekcha')
  await expect(page.getByTestId('lang-ru')).toHaveText('Русский')
})

for (const [code, msg] of [['uz', uz], ['ru', ru]] as const) {
  test(`parent registers, consents, adds a child, child logs in (${code})`, async ({ page, request }) => {
    const suffix = String(Date.now()).slice(-7)
    const email = `journey-${code}-${suffix}@example.test`
    const username = `e2e${code}${suffix}`

    await page.goto(code === 'uz' ? '/' : '/ru')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.home.title)
    await page.getByTestId('go-register').click()
    await signUpWithEmail(page, request, msg, email)
    const acceptButtons = page.getByRole('button', { name: msg.parent.accept })
    await expect(acceptButtons.first()).toBeVisible()
    // Accept one consent at a time: the list re-renders after each server round-trip.
    for (let remaining = await acceptButtons.count(); remaining > 0; remaining--) {
      await acceptButtons.first().click()
      await expect(acceptButtons).toHaveCount(remaining - 1)
    }
    await page.getByTestId('add-child').click()

    await page.getByLabel(msg.childForm.displayName).fill(`Yulduz ${suffix}`)
    await page.getByLabel(msg.childForm.username).fill(username)
    await page.getByLabel(msg.childForm.pin).fill('482915')
    await page.getByLabel(msg.childForm.birthYear).fill('2015')
    await page.getByLabel(msg.childForm.grade).fill('4')
    await page.getByRole('button', { name: msg.childForm.submit }).click()
    await expect(page.getByTestId('child-row')).toHaveCount(1)

    await page.getByRole('button', { name: msg.common.logout }).click()
    await page.goto(code === 'uz' ? '/child-login' : '/ru/child-login')
    await page.getByLabel(msg.childLogin.username).fill(username)
    await page.getByLabel(msg.childLogin.pin).fill('482915')
    await page.getByRole('button', { name: msg.childLogin.submit }).click()
    await expect(page.getByTestId('student-home')).toBeVisible()
  })
}

// Phase 1 privacy workflow: export is built by the Celery worker, the parent is notified and downloads it.
test('parent requests a data export, gets notified and downloads it (uz)', async ({ page, request }) => {
  const msg = uz
  await page.goto('/login')
  await signUpWithEmail(page, request, msg, `export-${Date.now()}@example.test`)

  // Just signed in, so no password is needed to confirm (recent sign-in re-authentication).
  await page.goto('/parent/privacy')
  await page.getByTestId('request-export').click()
  await expect(page.getByRole('status')).toHaveText(msg.privacy.exportRequested)

  // The worker processes the export asynchronously; poll the notification list.
  await expect(async () => {
    await page.goto('/parent/notifications')
    await expect(page.getByTestId('notification').first()).toContainText(msg.notifications.kinds.DATA_EXPORT_READY)
  }).toPass({ timeout: 30_000 })

  await page.goto('/parent/privacy')
  const download = page.waitForEvent('download')
  await page.getByRole('button', { name: msg.privacy.download }).click()
  expect((await download).suggestedFilename()).toMatch(/^ustozjon-export-.+\.json$/)
})
