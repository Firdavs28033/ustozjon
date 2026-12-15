import { createHmac, randomBytes } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import AxeBuilder from '@axe-core/playwright'
import { expect, test, type APIRequestContext, type Browser, type BrowserContext, type Page } from '@playwright/test'
import uz from '../../i18n/locales/uz.json' with { type: 'json' }
import ru from '../../i18n/locales/ru.json' with { type: 'json' }
import suz from '../../../studio/i18n/locales/uz.json' with { type: 'json' }
import sru from '../../../studio/i18n/locales/ru.json' with { type: 'json' }

// Phase 2 acceptance (ROADMAP AC2-1..AC2-6, owner's 15-step workflow), run once per language.
// Actors: a head teacher and a content editor (staff, TOTP MFA) in Studio; a student in the web app.
// Every actor has its own browser context: cookies on localhost are shared between ports.
// All data is synthetic. Staff accounts are created with the create_staff_user management command through
// E2E_MANAGE (default: the Compose backend service); passwords are random per run and never written to disk.
const STUDIO = process.env.E2E_STUDIO_URL ?? 'http://localhost:3001'
const MAILPIT = process.env.E2E_MAILPIT_URL ?? 'http://localhost:8025'
const MANAGE = process.env.E2E_MANAGE ?? 'docker compose exec -T backend python manage.py'
const REPO_ROOT = fileURLToPath(new URL('../../../', import.meta.url))

// 1x1 PNG, re-encoded by the server on upload.
const PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNoaGgAAAMEAYFL09IQAAAAAElFTkSuQmCC',
  'base64',
)

/** WCAG 2.1 AA automated check (axe-core): no serious or critical violations on the page as it is now. */
async function expectAccessible(page: Page, label: string) {
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze()
  const blocking = violations
    .filter((v) => v.impact === 'serious' || v.impact === 'critical')
    .map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(' ')).join(', ')}`)
  expect(blocking, `axe violations on ${label}`).toEqual([])
}

function createStaff(email: string, role: 'HEAD_TEACHER' | 'CONTENT_EDITOR'): string {
  const password = randomBytes(18).toString('base64url')
  const result = spawnSync(`${MANAGE} create_staff_user --email ${email} --role ${role} --password-stdin`, {
    cwd: REPO_ROOT,
    input: `${password}\n`,
    shell: true,
    encoding: 'utf8',
  })
  if (result.status !== 0) throw new Error(`create_staff_user failed: ${result.stderr}`)
  return password
}

/** RFC 6238 TOTP (SHA-1, 6 digits, 30 s), computed from the provisioning URI the Studio shows once. */
function totp(secretBase32: string, now = Date.now()): string {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
  let bits = ''
  for (const c of secretBase32.replace(/=+$/, '').toUpperCase()) bits += alphabet.indexOf(c).toString(2).padStart(5, '0')
  const key = Buffer.from(bits.match(/.{8}/g)!.map((b) => parseInt(b, 2)))
  const counter = Buffer.alloc(8)
  counter.writeBigUInt64BE(BigInt(Math.floor(now / 1000 / 30)))
  const hmac = createHmac('sha1', key).update(counter).digest()
  const offset = hmac[hmac.length - 1]! & 0xf
  const code = (hmac.readUInt32BE(offset) & 0x7fffffff) % 1_000_000
  return String(code).padStart(6, '0')
}

/** CSP violations reported in any Studio page (editor with KaTeX, TipTap, previews). */
const studioViolations: string[] = []

async function staffLogin(browser: Browser, prefix: string, m: typeof suz, email: string, password: string) {
  const context = await browser.newContext()
  const page = await context.newPage()
  page.on('console', (msg) => {
    if (/Content Security Policy/i.test(msg.text())) studioViolations.push(msg.text())
  })
  await page.goto(`${STUDIO}${prefix}/`)
  await page.getByLabel(m.login.email).fill(email)
  await page.getByLabel(m.login.password).fill(password)
  await page.getByRole('button', { name: m.login.submit }).click()
  await page.getByRole('button', { name: m.mfa.start }).click()
  const uri = await page.locator('code').innerText()
  const secret = new URL(uri.replace(/\s+/g, '')).searchParams.get('secret')!
  await page.getByLabel(m.mfa.code).fill(totp(secret))
  await page.getByRole('button', { name: m.mfa.verify }).click()
  await expect(page.getByTestId('stat-lessons')).toBeVisible()
  return { context, page }
}

async function latestCode(request: APIRequestContext, email: string): Promise<string> {
  for (let i = 0; i < 20; i++) {
    const body = await (await request.get(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(email)}`)).json()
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

/** Synthetic parent signs up (e-mail code), consents and creates a child; returns the child's credentials. */
async function createStudent(page: Page, request: APIRequestContext, msg: typeof uz, prefix: string, suffix: string) {
  const email = `cms-parent-${suffix}@example.test`
  const username = `cms${suffix}`
  await page.goto(`${prefix}/login`)
  await page.getByTestId('auth-email').click()
  await page.getByLabel(msg.auth.email).fill(email)
  await page.getByRole('button', { name: msg.auth.sendCode }).click()
  await page.getByLabel(msg.auth.code).fill(await latestCode(request, email))
  await page.getByRole('button', { name: msg.auth.continue }).click()
  await page.getByLabel(msg.auth.fullName).fill('Test Parent')
  await page.getByRole('button', { name: msg.auth.createAccount }).click()
  const accept = page.getByRole('button', { name: msg.parent.accept })
  await expect(accept.first()).toBeVisible()
  for (let remaining = await accept.count(); remaining > 0; remaining--) {
    await accept.first().click()
    await expect(accept).toHaveCount(remaining - 1)
  }
  await page.getByTestId('add-child').click()
  await page.getByLabel(msg.childForm.displayName).fill(`Lola ${suffix}`)
  await page.getByLabel(msg.childForm.username).fill(username)
  await page.getByLabel(msg.childForm.pin).fill('482915')
  await page.getByLabel(msg.childForm.birthYear).fill('2015')
  await page.getByLabel(msg.childForm.grade).fill('4')
  await page.getByRole('button', { name: msg.childForm.submit }).click()
  await expect(page.getByTestId('child-row')).toHaveCount(1)
  await page.getByRole('button', { name: msg.common.logout }).click()
  await page.goto(`${prefix}/child-login`)
  await page.getByLabel(msg.childLogin.username).fill(username)
  await page.getByLabel(msg.childLogin.pin).fill('482915')
  await page.getByRole('button', { name: msg.childLogin.submit }).click()
  await expect(page.getByTestId('student-home')).toBeVisible()
}

async function addNode(page: Page, m: typeof suz, opener: ReturnType<Page['getByTestId']>, titles: { uz: string; ru: string }, code?: string) {
  await opener.click()
  const form = page.getByTestId('node-form')
  await form.locator('#node-title-uz').fill(titles.uz)
  await form.locator('#node-title-ru').fill(titles.ru)
  if (code) await form.locator('#node-code').fill(code)
  await form.getByTestId('node-save').click()
  await expect(form).toHaveCount(0)
}

/** Opens a collapsed tree row (deeper levels start collapsed). */
async function expand(node: ReturnType<Page['locator']>) {
  const toggle = node.locator(':scope > div > button[aria-expanded]').first()
  if ((await toggle.getAttribute('aria-expanded')) === 'false') await toggle.click()
}

function row(page: Page, kind: string, title: string) {
  return page.locator(`[data-testid="tree-${kind}"][data-title="${title}"]`)
}

/** Writes the open translation: plain text, a block formula and (optionally) an image. */
async function writeBody(page: Page, m: typeof suz, text: string, latex: string, imageAlt?: string) {
  const editor = page.locator('[data-testid="rich-editor"] .ProseMirror')
  await editor.click()
  await page.keyboard.type(text)
  await page.getByTestId('editor-formula').click()
  await page.getByTestId('formula-input').fill(latex)
  await page.getByTestId('formula-block').click()
  if (imageAlt) {
    await page.getByRole('button', { name: m.editor.image, exact: true }).click()
    await page.locator('#image-file').setInputFiles({ name: 'diagram.png', mimeType: 'image/png', buffer: PNG })
    await page.locator('#image-alt').fill(imageAlt)
    await page.getByRole('button', { name: m.editor.upload }).click()
    await expect(editor.locator('img')).toHaveCount(1)
  }
  await page.getByTestId('save').click()
  await expect(page.getByRole('status').filter({ hasText: m.lesson.saved })).toBeVisible()
}

async function workflow(page: Page, m: typeof suz, locale: 'uz' | 'ru', action: string, done: string) {
  // The editor is client-only, so its presence means the page has hydrated and tab clicks are handled.
  await expect(page.getByTestId('rich-editor')).toBeVisible()
  const tab = page.getByTestId(`locale-tab-${locale}`)
  await tab.click()
  await expect(tab).toHaveAttribute('aria-selected', 'true')
  await page.getByTestId(`action-${action}`).click()
  await expect(page.getByRole('status').filter({ hasText: done })).toBeVisible()
}

// Fail fast instead of waiting for the whole test timeout.
test.use({ actionTimeout: 15_000 })

for (const [code, msg, m] of [['uz', uz, suz], ['ru', ru, sru]] as const) {
  test(`head teacher builds, reviews and publishes a bilingual lesson; a student reads it (${code})`, async ({ browser }) => {
    test.setTimeout(240_000)
    const prefix = code === 'uz' ? '' : '/ru'
    const suffix = `${code}${String(Date.now()).slice(-7)}`
    const headEmail = `head-${suffix}@example.test`
    const editorEmail = `editor-${suffix}@example.test`
    const headPassword = createStaff(headEmail, 'HEAD_TEACHER')
    const editorPassword = createStaff(editorEmail, 'CONTENT_EDITOR')
    const names = {
      subject: { uz: `Matematika ${suffix}`, ru: `Математика ${suffix}` },
      course: { uz: `Prezident maktabiga tayyorlov ${suffix}`, ru: `Подготовка в Президентскую школу ${suffix}` },
      module: { uz: 'Sonlar', ru: 'Числа' },
      topic: { uz: 'Kasrlar', ru: 'Дроби' },
    }
    const lesson = { uz: `Kasrlar bilan tanishuv ${suffix}`, ru: `Знакомство с дробями ${suffix}` }

    // 1. Head teacher signs in with password + TOTP.
    const head = await staffLogin(browser, prefix, m, headEmail, headPassword)
    const hp = head.page

    // 2-5. Subject -> course -> module -> topic (OD-24 order), all published.
    await hp.goto(`${STUDIO}${prefix}/content`)
    await addNode(hp, m, hp.getByTestId('add-subject'), names.subject, `math-${suffix}`)
    const subject = row(hp, 'subject', names.subject[code])
    await addNode(hp, m, subject.getByTestId('add-course'), names.course)
    const course = row(hp, 'course', names.course[code])
    await addNode(hp, m, course.getByTestId('add-module'), names.module)
    const module = course.locator(`[data-testid="tree-module"][data-title="${names.module[code]}"]`)
    await expand(module)
    await addNode(hp, m, module.getByTestId('add-topic'), names.topic)
    const topic = module.locator(`[data-testid="tree-topic"][data-title="${names.topic[code]}"]`)
    await expand(topic)
    for (const [kind, node] of [['subject', subject], ['course', course], ['module', module], ['topic', topic]] as const) {
      await node.getByTestId(`publish-${kind}`).first().click()
      await expect(node.locator(`[data-status="PUBLISHED"]`).first()).toBeVisible()
    }

    await expectAccessible(hp, 'Studio content tree')

    // A planned VIDEO lesson (placeholder) and a draft lesson in the same topic: neither may block or leak.
    await topic.getByTestId('add-lesson').click()
    await hp.locator('#lesson-title').fill(`Video ${suffix}`)
    await hp.getByRole('radio', { name: m.lessonType.VIDEO }).check()
    await hp.getByTestId('lesson-create').click()
    await expect(hp.getByRole('note').filter({ hasText: m.lesson.placeholderNote })).toBeVisible()
    await hp.goto(`${STUDIO}${prefix}/content`)
    await expand(module)
    await expand(topic)
    await topic.getByTestId('add-lesson').click()
    await hp.locator('#lesson-title').fill(`Draft ${suffix}`)
    await hp.getByTestId('lesson-create').click()
    await expect(hp.getByTestId('lesson-heading')).toHaveText(`Draft ${suffix}`)
    const draftLessonId = hp.url().split('/lessons/')[1]!.replace(/\/$/, '')

    // 6. Uzbek text lesson with a formula and an image.
    await hp.goto(`${STUDIO}${prefix}/content`)
    await expand(module)
    await expand(topic)
    await topic.getByTestId('add-lesson').click()
    await hp.locator('#lesson-title').fill(lesson.uz)
    await hp.getByRole('radio', { name: m.lang.uz }).check()
    await hp.getByTestId('lesson-create').click()
    await expect(hp.getByTestId('lesson-heading')).toHaveText(lesson.uz)
    const lessonUrl = hp.url()
    const lessonId = lessonUrl.split('/lessons/')[1]!.replace(/\/$/, '')
    await writeBody(hp, m, 'Kasr butunning qismini bildiradi.', '\\frac{1}{2}+\\frac{1}{4}=\\frac{3}{4}', 'Doira yarmi')

    // 7. Russian translation, shown next to the Uzbek source.
    await hp.getByTestId('locale-tab-ru').click()
    await hp.locator('#new-translation-title').fill(lesson.ru)
    await hp.getByTestId('add-translation').click()
    await expect(hp.locator('#translation-title')).toHaveValue(lesson.ru)
    await writeBody(hp, m, 'Дробь обозначает часть целого.', '\\frac{1}{2}+\\frac{1}{4}=\\frac{3}{4}')

    // 8. Preview both languages with the student renderer (KaTeX rendered, no raw LaTeX).
    await expectAccessible(hp, 'Studio lesson editor')
    await hp.getByTestId('tab-preview').click()
    const previews = hp.getByTestId('lesson-preview')
    await expect(previews).toHaveCount(2)
    await expect(previews.nth(0)).toContainText(lesson.uz)
    await expect(previews.nth(1)).toContainText(lesson.ru)
    await expect(previews.nth(0).locator('.katex').first()).toBeVisible()
    await hp.getByTestId('tab-edit').click()

    // 9. Submit both translations for review. The author cannot approve their own work.
    await workflow(hp, m, 'uz', 'submit', m.lesson.done.submit)
    await workflow(hp, m, 'ru', 'submit', m.lesson.done.submit)
    await expect(hp.getByTestId('action-approve')).toHaveCount(0)

    // 10a. A second staff member (content editor) reviews and approves; they have no publish permission.
    const editor = await staffLogin(browser, prefix, m, editorEmail, editorPassword)
    const ep = editor.page
    await ep.goto(`${STUDIO}${prefix}/review`)
    await expect(ep.getByRole('link', { name: lesson.uz })).toBeVisible()
    await ep.goto(lessonUrl)
    await workflow(ep, m, 'uz', 'approve', m.lesson.done.approve)
    await workflow(ep, m, 'ru', 'approve', m.lesson.done.approve)
    await expect(ep.getByTestId('action-publish')).toHaveCount(0)

    // 14. Unauthorized users cannot publish or modify: the server refuses even a crafted request.
    const csrf = (await editor.context.cookies()).find((c) => c.name === 'uz_csrftoken')?.value ?? ''
    const detail = await ep.request.get(`${STUDIO}/api/v1/studio/cms/lessons/${lessonId}/`)
    const translations = (await detail.json()).translations as { id: string; locale: string }[]
    const uzTranslation = translations.find((t) => t.locale === 'uz')!.id
    const forged = await ep.request.post(`${STUDIO}/api/v1/studio/cms/translations/${uzTranslation}/publish/`, {
      headers: { 'X-CSRFToken': csrf },
      data: {},
    })
    expect(forged.status()).toBe(403)
    const structure = await ep.request.post(`${STUDIO}/api/v1/studio/cms/subjects/`, {
      headers: { 'X-CSRFToken': csrf },
      data: { code: `x-${suffix}`, translations: { uz: { title: 'X' } } },
    })
    expect(structure.status()).toBe(403)
    await editor.context.close()

    // 10b. Head teacher publishes both languages.
    await hp.reload()
    await workflow(hp, m, 'uz', 'publish', m.lesson.done.publish)
    await workflow(hp, m, 'ru', 'publish', m.lesson.done.publish)

    // 15. History and audit journal are preserved.
    await hp.getByTestId('tab-history').click()
    const journal = hp.getByTestId('history-journal')
    for (const action of ['created', 'submit', 'approve', 'publish'] as const) {
      await expect(journal.getByText(m.history.action[action], { exact: true }).first()).toBeVisible()
    }
    await expectAccessible(hp, 'Studio lesson history')
    await head.context.close()

    // 11-13. The student reads the published lesson in the selected language; drafts and the planned video
    // lesson stay hidden and do not block the topic.
    const studentContext: BrowserContext = await browser.newContext()
    const sp = await studentContext.newPage()
    const violations: string[] = []
    sp.on('console', (m) => {
      if (/Content Security Policy/i.test(m.text())) violations.push(m.text())
    })
    await createStudent(sp, studentContext.request, msg, prefix, suffix)
    await sp.getByTestId('course-card').filter({ hasText: names.course[code] }).click()
    await expect(sp.getByTestId('course-title')).toHaveText(names.course[code])
    const outline = sp.getByTestId('outline-lesson')
    await expect(outline).toHaveCount(1)
    await expectAccessible(sp, 'student course outline')
    await expect(outline.first()).toHaveText(lesson[code])
    await outline.first().getByRole('link').click()
    await expect(sp.getByTestId('lesson-title')).toHaveText(lesson[code])
    const article = sp.getByTestId('lesson')
    await expect(article.locator('.katex').first()).toBeVisible()
    if (code === 'uz') {
      const img = article.locator('figure img')
      await expect(img).toHaveAttribute('alt', 'Doira yarmi')
      await expect.poll(() => img.evaluate((el) => (el as HTMLImageElement).naturalWidth)).toBeGreaterThan(0)
    }
    await expectAccessible(sp, 'student lesson')
    // The other language is offered explicitly, never substituted.
    const other = code === 'uz' ? 'ru' : 'uz'
    await sp.getByRole('link', { name: msg.learn.openIn.replace('{lang}', msg.learn.lang[other]) }).click()
    await expect(sp.getByTestId('lesson-title')).toHaveText(lesson[other])
    // Unpublished content is not reachable by id either.
    const hidden = await sp.request.get(`/api/v1/learn/lessons/${draftLessonId}/`)
    expect(hidden.status()).toBe(404)
    expect(violations).toEqual([])
    expect(studioViolations).toEqual([])
    await studentContext.close()
  })
}
