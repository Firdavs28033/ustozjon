import { expect, test, type APIRequestContext, type Page } from '@playwright/test'
import uz from '../../i18n/locales/uz.json' with { type: 'json' }
import ru from '../../i18n/locales/ru.json' with { type: 'json' }

// Passwordless parent auth (ADR-0012) against the local stack. Telegram is the MOCK provider: the test plays the
// role of Telegram by posting signed webhook updates (secret generated per run), and reads the bot's replies from
// the Mailpit sink. This proves the Ustozjon side of the flow only, NOT real Telegram delivery. Synthetic data only.
const MAILPIT = process.env.E2E_MAILPIT_URL ?? 'http://localhost:8025'
const API = process.env.E2E_API_URL ?? 'http://localhost:8000'
const WEBHOOK_SECRET = process.env.E2E_TELEGRAM_WEBHOOK_SECRET ?? ''

async function mailText(request: APIRequestContext, query: string, match: RegExp, notValue?: string): Promise<RegExpExecArray> {
  for (let i = 0; i < 30; i++) {
    const res = await request.get(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(query)}`)
    const messages = ((await res.json()).messages ?? []) as { ID: string }[]
    // Newest first. `notValue` skips an already-used value until the newer mail is indexed.
    const newest = messages[0]
    if (newest) {
      const msg = await (await request.get(`${MAILPIT}/api/v1/message/${newest.ID}`)).json()
      const found = match.exec(msg.Text as string)
      if (found && found[1] !== notValue) return found
    }
    await new Promise((r) => setTimeout(r, 500))
  }
  throw new Error(`no mail matching ${match} for ${query}`)
}

async function telegram(request: APIRequestContext, update: Record<string, unknown>) {
  const res = await request.post(`${API}/api/v1/auth/telegram/webhook/`, {
    data: { update_id: Date.now(), ...update },
    headers: { 'X-Telegram-Bot-Api-Secret-Token': WEBHOOK_SECRET },
  })
  expect(res.status()).toBe(200)
}

function tgUser(id: number, lang: string) {
  return { id, is_bot: false, first_name: 'Synthetic', language_code: lang }
}

async function openBot(request: APIRequestContext, page: Page, userId: number, lang: string): Promise<string> {
  const link = await page.getByTestId('telegram-open').first().getAttribute('href')
  const nonce = new URL(link!).searchParams.get('start')!
  expect(nonce.length).toBeGreaterThanOrEqual(32)
  await telegram(request, {
    message: { message_id: 1, chat: { id: userId, type: 'private' }, from: tgUser(userId, lang), text: `/start ${nonce}` },
  })
  // The bot's confirmation message carries the challenge id in its button data ("a:<id>").
  const found = await mailText(request, `MOCK TELEGRAM ${userId}`, /"a:([0-9a-f-]{36})"/)
  return found[1]!
}

async function press(request: APIRequestContext, userId: number, lang: string, data: string) {
  await telegram(request, {
    callback_query: { id: `cb${Date.now()}`, from: tgUser(userId, lang), message: { message_id: 1, chat: { id: userId, type: 'private' } }, data },
  })
}

async function finishRegistration(page: Page, msg: typeof uz) {
  await expect(page.getByLabel(msg.auth.fullName)).toBeVisible()
  await page.getByLabel(msg.auth.fullName).fill('Synthetic Parent')
  await page.getByRole('button', { name: msg.auth.createAccount }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.parent.title)
}

for (const [code, msg] of [['uz', uz], ['ru', ru]] as const) {
  const prefix = code === 'uz' ? '' : '/ru'

  test(`login page shows enabled methods, child login and links (${code})`, async ({ page }) => {
    await page.goto(`${prefix}/login`)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.auth.title)
    await expect(page.getByTestId('auth-telegram')).toHaveText(msg.auth.withTelegram)
    await expect(page.getByTestId('auth-email')).toHaveText(msg.auth.withEmail)
    await expect(page.getByTestId('go-child-login')).toHaveText(msg.auth.childLink)
    await page.getByTestId('go-privacy').click()
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.privacyPolicy.title)
    await page.goto(`${prefix}/help`)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.help.title)
    // No paid-plan promotion on the sign-in screen.
    await expect(page.locator('body')).not.toContainText(/premium|премиум/i)
  })

  test(`parent signs up and back in with an e-mail code (${code})`, async ({ page, request }) => {
    test.setTimeout(180_000)
    const email = `e2e-${code}-${Date.now()}@example.test`
    await page.goto(`${prefix}/login`)
    await page.getByTestId('auth-email').click()
    await page.getByLabel(msg.auth.email).fill(email)
    await page.getByRole('button', { name: msg.auth.sendCode }).click()
    await expect(page.getByRole('status')).toHaveText(msg.auth.emailSent)
    const first = await mailText(request, email, /\b(\d{6})\b/)
    await page.getByLabel(msg.auth.code).fill(first[1]!)
    await page.getByRole('button', { name: msg.auth.continue }).click()
    await finishRegistration(page, msg)

    // Sign out and back in: same account, no registration step. (Resend cooldown is 60 s per address.)
    await page.getByRole('button', { name: msg.common.logout }).click()
    await page.waitForTimeout(61_000)
    await page.goto(`${prefix}/login`)
    await page.getByTestId('auth-email').click()
    await page.getByLabel(msg.auth.email).fill(email)
    await page.getByRole('button', { name: msg.auth.sendCode }).click()
    const second = await mailText(request, email, /\b(\d{6})\b/, first[1])
    await page.getByLabel(msg.auth.code).fill(second[1]!)
    await page.getByRole('button', { name: msg.auth.continue }).click()
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(msg.parent.title)
  })

  test(`parent signs up with Telegram one-click (${code})`, async ({ page, request }) => {
    test.skip(!WEBHOOK_SECRET, 'E2E_TELEGRAM_WEBHOOK_SECRET not set')
    const userId = 700_000_000 + Math.floor(Math.random() * 99_999_999)
    await page.goto(`${prefix}/login`)
    await page.getByTestId('auth-telegram').click()
    await expect(page.getByTestId('telegram-waiting')).toContainText(msg.auth.waitingTelegram)
    const challengeId = await openBot(request, page, userId, code)
    // Opening the bot alone does not sign in: the page keeps waiting until the parent confirms.
    await page.waitForTimeout(2500)
    await expect(page.getByTestId('telegram-waiting')).toBeVisible()
    await press(request, userId, code, `a:${challengeId}`)
    await finishRegistration(page, msg)
  })

  test(`parent signs up with a Telegram code (${code})`, async ({ page, request }) => {
    test.skip(!WEBHOOK_SECRET, 'E2E_TELEGRAM_WEBHOOK_SECRET not set')
    const userId = 800_000_000 + Math.floor(Math.random() * 99_999_999)
    await page.goto(`${prefix}/login`)
    await page.getByTestId('auth-telegram').click()
    const challengeId = await openBot(request, page, userId, code)
    await page.getByTestId('telegram-use-code').click()
    await press(request, userId, code, `c:${challengeId}`)
    const found = await mailText(request, `MOCK TELEGRAM ${userId}`, /\b(\d{6})\b/)
    await page.getByLabel(msg.auth.code).fill(found[1]!)
    await page.getByRole('button', { name: msg.auth.continue }).click()
    await finishRegistration(page, msg)
  })
}
