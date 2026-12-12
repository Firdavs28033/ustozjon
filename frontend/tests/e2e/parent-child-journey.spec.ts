import { expect, test, type APIRequestContext } from '@playwright/test'
import uz from '../../i18n/locales/uz.json' with { type: 'json' }
import ru from '../../i18n/locales/ru.json' with { type: 'json' }

// Journey 1 (TEST_STRATEGY): parent registers with OTP (MOCK SMS sink), consents, creates a child; child logs in.
// All data is synthetic.
const MAILPIT = process.env.E2E_MAILPIT_URL ?? 'http://localhost:8025'

async function latestOtp(request: APIRequestContext, phone: string): Promise<string> {
  for (let i = 0; i < 20; i++) {
    const res = await request.get(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(phone)}`)
    const body = await res.json()
    const id = body.messages?.[0]?.ID
    if (id) {
      const msg = await (await request.get(`${MAILPIT}/api/v1/message/${id}`)).json()
      const match = /Code: (\d{6})/.exec(msg.Text)
      if (match) return match[1]!
    }
    await new Promise((r) => setTimeout(r, 500))
  }
  throw new Error('OTP not delivered to the mock sink')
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
    const phone = `+99890${suffix}`
    const username = `e2e${code}${suffix}`

    await page.goto(code === 'uz' ? '/' : '/ru')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.home.title)
    await page.getByTestId('go-register').click()

    await page.getByLabel(msg.register.phone).fill(phone)
    await page.getByRole('button', { name: msg.register.sendCode }).click()
    await expect(page.getByTestId('mock-notice')).toBeVisible()
    await page.getByLabel(msg.register.code).fill(await latestOtp(request, phone))
    await page.getByLabel(msg.register.fullName).fill('Test Parent')
    await page.getByLabel(msg.register.password, { exact: true }).fill('Synthetic-Pass-2026')
    await page.getByRole('button', { name: msg.register.submit }).click()

    await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.parent.title)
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
  const phone = `+99891${String(Date.now()).slice(-7)}`
  await page.goto('/register')
  await page.getByLabel(msg.register.phone).fill(phone)
  await page.getByRole('button', { name: msg.register.sendCode }).click()
  await page.getByLabel(msg.register.code).fill(await latestOtp(request, phone))
  await page.getByLabel(msg.register.fullName).fill('Test Parent Export')
  await page.getByLabel(msg.register.password, { exact: true }).fill('Synthetic-Pass-2026')
  await page.getByRole('button', { name: msg.register.submit }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.parent.title)

  await page.goto('/parent/privacy')
  await page.getByLabel(msg.privacy.password).fill('Synthetic-Pass-2026')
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
