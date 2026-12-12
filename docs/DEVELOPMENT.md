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
| Mailpit (mail + **MOCK SMS** sink) | http://localhost:8025 | OTP codes appear here as `[MOCK SMS]` messages |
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
1. Open http://localhost:3000 → "Ota-ona sifatida ro‘yxatdan o‘tish".
2. Enter any `+998…` number, press "Kod yuborish", read the code in Mailpit, finish registration.
3. Accept both consents, add a child (nickname, login, 6-digit PIN, birth year, grade).
4. Log out, open "Men o‘quvchiman" and sign in with the child's login and PIN — or use
   "Shu qurilmada farzandim kirsin" from the parent page.

## Staff accounts and Studio
Staff accounts are created by an operator (no self sign-up):
```bash
docker compose exec backend python manage.py create_staff_user --email teacher@example.test --role TEACHER
```
Sign in at http://localhost:3001, set up TOTP with an authenticator app, then Studio opens. Without MFA every
Studio API call returns `403 mfa_required`.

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

# E2E against a running stack (raise the per-IP OTP limit for repeated local runs)
THROTTLE_OTP_REQUEST_IP=1000/hour docker compose up -d --build --wait
pnpm --filter @ustozjon/frontend exec playwright install chromium
pnpm --filter @ustozjon/frontend e2e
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
