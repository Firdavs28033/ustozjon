# Local development

Phase 1 runs on developer machines only (OD-07). Everything here is free and local. All data is synthetic.

## Requirements
- Docker with Docker Compose v2.
- For working on code without Docker: Python 3.13 with [uv](https://docs.astral.sh/uv/), Node.js 22 with pnpm 10
  (`corepack enable`), PostgreSQL 17 and Redis.

## Start the whole stack
```bash
cp .env.example .env          # optional; compose.yaml has local-only defaults
docker compose up --build
```

| Service | URL | Notes |
|---|---|---|
| Student + parent app | http://localhost:3000 | Uzbek (Latin) default, `/ru/…` for Russian |
| Ustozjon Studio | http://localhost:3001 | staff only; TOTP MFA required |
| API | http://localhost:8000/api/v1/ | OpenAPI schema at `/api/v1/schema/` (development only) |
| Mailpit (local mail + **MOCK Telegram/SMS** sink) | http://localhost:8025 | e-mail sign-in codes; bot messages appear as `[MOCK TELEGRAM]` |
| PostgreSQL / Redis | localhost:5432 / localhost:6379 | bound to 127.0.0.1 only |

On start the backend applies migrations and runs `seed_dev`: draft consent documents (clearly marked as **not legal
text**), the 14 regions and the default feature flags.

The web containers serve production builds. For hot reload run the apps on the host instead:
```bash
pnpm install
pnpm --filter @ustozjon/frontend dev     # :3000, proxies /api to localhost:8000
pnpm --filter @ustozjon/studio dev       # :3001
```

Use separate browser profiles for the student app and Studio: on `localhost` they share the API session cookie
(R-23).

## Try the main journey
1. Open http://localhost:3000 → "Ota-ona sifatida boshlash" (or http://localhost:3000/login).
2. "Email orqali kirish" → any `…@example.test` address → read the 6-digit code in Mailpit → enter your name.
   Telegram with the mock provider: the bot's messages (with buttons) appear in Mailpit; to click a button you post
   a webhook update yourself (see `frontend/tests/e2e/auth.spec.ts`; set `TELEGRAM_WEBHOOK_SECRET` in `.env`).
   A real bot: create one with @BotFather (free), put `TELEGRAM_PROVIDER=…AiogramTelegramProvider`,
   `TELEGRAM_BOT_TOKEN` and `TELEGRAM_BOT_USERNAME` in `.env` (never commit it), run
   `docker compose --profile telegram up`.
3. Accept both consents, add a child (nickname, login, 6-digit PIN, birth year, grade).
4. Log out, open "Men o‘quvchiman" and sign in with the child's login and PIN — or use
   "Shu qurilmada farzandim kirsin" from the parent page.

## Phase 1 parent workflows
- **Guardians:** parent page → "Vasiylar" → invite a second parent by e-mail. The invitation e-mail with the link
  appears in Mailpit. The invitee signs up with that e-mail address, accepts both consents, opens the link and accepts;
  the first parent gets a notification and approves.
- **Data and privacy:** parent page → "Ma’lumotlar va maxfiylik". Export and deletion need the current password or a sign-in within the last 10 minutes.
  Exports are built by the Celery worker (notification when ready); deletions are scheduled 14 days ahead and can be
  cancelled. `beat` runs `process_due_data_requests` every minute.
- **Districts:** `seed_dev` loads 14 regions and 209 districts (`load_districts`, marked UNVERIFIED).

## Staff accounts and Studio
The first `SUPER_ADMIN` is created by an operator (no self sign-up, and `SUPER_ADMIN` cannot be invited):
```bash
docker compose exec backend python manage.py create_staff_user --email admin@example.test --role SUPER_ADMIN
```
A signed-in `SUPER_ADMIN` (after MFA) invites other staff at http://localhost:3001/staff-invites; the e-mail with the
`/accept-invite#token=…` link appears in Mailpit (72 h, single use).
Sign in at http://localhost:3001, set up TOTP with an authenticator app, then Studio opens. Without MFA every
Studio API call returns `403 mfa_required`.

## Course content in Studio (Phase 2)
A `HEAD_TEACHER` (or `SUPER_ADMIN`-invited `TEACHER` / `CONTENT_EDITOR`) signs in at http://localhost:3001 and opens
**Kontent**:
1. Add a subject (Fan), then a course, module and topic inside it (Fan → Kurs → Modul → Mavzu → Dars). Titles can
   be entered in one or both languages. Publish each level with **Nashr etish**.
2. Add a lesson to a topic. Only implemented types (TEXT) can be published; other types are kept as placeholders and
   never shown to students.
3. Write the lesson (formulas with the **Formula** button, images with **Rasm**), save, add the other language next
   to the source text, preview both languages, then **Ko‘rib chiqishga yuborish**.
4. A *different* staff member with review permission approves (reviewer ≠ author); a head teacher publishes.
5. Students see the lesson at http://localhost:3000/student in the selected language.

Lesson images are stored privately under `MEDIA_PRIVATE_ROOT` (compose: named volume `media`). Data exports are
encrypted with `DATA_EXPORT_KEYS` (`kid:secret[,…]`, first key encrypts; dev placeholder in `compose.yaml`, production
needs real secrets of ≥ 32 characters, see SECURITY.md §9).

## Tests and checks
```bash
# Backend (needs PostgreSQL; set POSTGRES_* env vars if not using the defaults)
cd backend
uv sync
uv run pybabel compile -d locale -D django
uv run pytest                      # unit, flow, authorization-matrix tests
uv run ruff check . && uv run ruff format --check . && uv run mypy . && uv run lint-imports
uv run bandit -q -c pyproject.toml -r ustozjon config

# Web
pnpm -r lint && pnpm -r typecheck && pnpm -r test && pnpm -r build

# E2E against a running stack (raise per-IP auth limits for repeated local runs; the webhook secret lets the
# tests play the role of Telegram against the mock provider)
export TELEGRAM_WEBHOOK_SECRET=$(python3 -c "import secrets;print(secrets.token_urlsafe(32))")
export E2E_TELEGRAM_WEBHOOK_SECRET=$TELEGRAM_WEBHOOK_SECRET
THROTTLE_OTP_REQUEST_IP=1000/hour THROTTLE_AUTH_START_IP=1000/hour docker compose up -d --build --wait
pnpm --filter @ustozjon/frontend exec playwright install chromium
pnpm --filter @ustozjon/frontend e2e
# The Phase 2 CMS journey creates synthetic staff with `create_staff_user` through E2E_MANAGE
# (default: `docker compose exec -T backend python manage.py`) and checks CSP and axe (WCAG 2.1 AA) on its pages.
```
CI (`.github/workflows/ci.yml`) runs all of the above plus gitleaks, Semgrep and dependency audits on every pull
request.

## Conventions
- Translations: backend messages in `backend/locale/{uz,ru}/LC_MESSAGES/django.po` (compiled with Babel); web strings
  in `frontend/i18n/locales/*.json` and `studio/i18n/locales/*.json`. ESLint rejects raw template text and `v-html`;
  tests require identical keys in both languages.
- New API endpoint ⇒ add it to `backend/tests/test_authz_matrix.py` (CI fails otherwise).
- New feature behind a flag ⇒ add it to `ustozjon/platform/flags.py` and decorate the view with `require_flag`.
- Never commit `.env`, real personal data or the design-package PNGs.
