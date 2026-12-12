# Phase 1 — status

Started 2026-12-12 with the owner's approval. Local development environment only. Spending: 0.
This file tracks acceptance criteria (ROADMAP §Phase 1). Final report: [`PHASE_1_REPORT.md`](PHASE_1_REPORT.md).

## Part 1 (PR #2, branch `claude/project-thread-ry2snp`)

| Criterion | Status | Evidence |
|---|---|---|
| AC1-1 `docker compose up` from a clean clone, no paid services | Met locally; CI job `e2e` re-verifies on GitHub | `compose.yaml`, `docs/DEVELOPMENT.md` |
| AC1-2 Parent registers (any enabled method; since ADR-0012 the E2E uses an e-mail code), consents, creates child; child logs in; uz and ru | Met | `identity/tests/test_flows.py`, `frontend/tests/e2e/parent-child-journey.spec.ts` (uz + ru) |
| AC1-3 Staff cannot reach Studio API without TOTP MFA | Met | `test_staff_cannot_reach_studio_without_mfa`, authz matrix row `studio-whoami` |
| AC1-4 Authz matrix for every endpoint | Met | `backend/tests/test_authz_matrix.py` (fails CI if a URL or view method has no entry) |
| AC1-5 Flags enforced server-side, disabled → 404 | Met | `platform/tests/test_flags.py` |
| AC1-6 i18n key parity, raw-string lint, uz default verified by E2E | Met | `tests/unit/i18n.test.ts` (both apps), ESLint `no-raw-text`, E2E "Uzbek (Latin) is the default language" |
| AC1-7 CI: ruff, mypy, bandit, semgrep, pip-audit, npm audit, gitleaks, pytest, vitest, Playwright | Met — all CI jobs green on PR #2 (head `ac27dd2`); re-verified after part 2 | `.github/workflows/ci.yml`. Locally run: all except Semgrep (registry blocked in the build sandbox) |
| AC1-8 Lock files pinned; ADR-0009 updated | Met | `backend/uv.lock`, `pnpm-lock.yaml`, ADR-0009 "Phase 1 result" |
| AC1-9 Mock providers refused in production | Met | `core/tests/test_core.py` (runtime loader + system check `ustozjon.E001`) |
| AC1-10 Tokens with verified contrast; text language selector; no flags | Met | `packages/design-tokens` (22 measured pairs), `LanguageSwitcher.vue` |

Security controls in this part: T1 (UUIDv7 public IDs, queryset scoping, 404 for other families' children, authz
matrix), T2 (throttles per IP/phone, OTP 6 digits / 5 attempts / 5 min, hashed OTP and phone, generic errors, Argon2),
T3 (session rotation on login and MFA, revocable sessions, PIN lockout + `identity.account_locked` event, staff
30-min idle timeout, encrypted TOTP secrets, TOTP replay protection), T4 (no `v-html` lint, strict API CSP),
T5 (CSRF on unsafe methods, SameSite=Lax), T10 (gitleaks clean, no secrets in repo or frontend), T18 (JSON logs with
PII scrubbing, IP hashing in audit/consent).

## Part 2 (same PR #2) — remaining Phase 1 requirements from the owner's 2026-12-12 message

| Requirement | Status | Evidence |
|---|---|---|
| Uzbekistan districts reference data | Done, **data UNVERIFIED** (R-25) | 209 districts in `geo/data/districts.json`, loader `load_districts`, `geo/tests/test_geo.py` |
| Account data export and deletion | Done (flag `data_requests` on) | `identity/privacy.py`, `identity/tests/test_privacy.py`, parent page `/parent/privacy`, E2E export test |
| Secure staff invitation | Done | `identity/invitations.py`, `test_invitations.py`, Studio `/staff-invites`, `/accept-invite`; browser smoke |
| Guardian invitation | Done (flag `guardian_invites` on) | `test_invitations.py`, `/parent/children/{id}/guardians`, `/guardian-invite`; browser smoke |
| Parent notifications | Done (in-app; SMS/e-mail delivery is a production blocker) | `ustozjon/notifications/`, `test_notifications.py`, `/parent/notifications` |
| uz/ru localization verification | Done (automated); native-speaker review still needed (R-22) | key/placeholder parity, every backend error code present in both web catalogs, `.po` completeness, U+2018 apostrophe check (`core/tests/test_localization.py`, `tests/unit/i18n.test.ts`) |
| Lighthouse performance | Done — budget met | `docs/quality/LIGHTHOUSE_PHASE_1.md` (Perf 100, JS 101–104 KB gzip, LCP ~0.76 s simulated) |
| AI Ustozjon mascot technology evaluation | Done — recommendation, owner decides (OD-09) | `docs/research/MASCOT_TECHNOLOGY_EVALUATION.md` |
| Auth/authz security review | Done — 3 findings fixed, 4 open/accepted | `docs/security/AUTH_SECURITY_REVIEW_PHASE_1.md` |
| OD-18 team and targets | Recorded | `OPEN_DECISIONS.md`, `ROADMAP.md` |

### Test and check results (local, 2026-12-12, actual output)
- Backend: `pytest` **153 passed**; ruff, ruff format, mypy (83 files), import-linter (6 contracts kept), bandit,
  pip-audit ("No known vulnerabilities found"), `makemigrations --check` ("No changes detected") — all clean.
- Web (frontend + studio): ESLint, `nuxt typecheck`, Vitest **5 + 5 passed**, production builds OK.
- Playwright (compose stack): **4 passed** (uz default; uz and ru parent→child journey; export → notification →
  download).
- Browser smoke (not in CI): guardian invite → accept → approve (invitee sees 0 children before, 1 after);
  child deletion scheduled and cancelled; staff invite accepted once, reuse rejected; new teacher gets 403 from the
  Studio API before MFA.
- gitleaks: no leaks. `pnpm audit`: 0 high/critical (CI gate); 6 moderate in build tooling (`glob`, `minimatch`,
  transitive) — not runtime code, tracked for the next dependency update.
- Semgrep runs only in CI (registry blocked in the build sandbox). GitHub CI results are in PR #2.

### Open items before Phase 1 can be closed
- Owner review and approval of PR #2 (not merged).
- GitGuardian check stays red only because of the historical throwaway CI password in an old commit; the owner can
  mark incidents 43106447 (old CI password) and 43106696 (synthetic test password, literal since removed) as false positives in the GitGuardian dashboard (no history rewrite without approval).
- Native-speaker review of uz/ru texts (R-22); SOATO verification of districts (R-25).
- OD-09 mascot strategy approved 2026-12-12; OD-29 object storage (Phase 2).

## Part 3 (same PR #2) — authentication revision (owner spec 2026-12-12, ADR-0012)

| Requirement | Status | Evidence |
|---|---|---|
| Telegram one-click (deep link + confirm, browser exchange) | Done, **mock Telegram only** (R-28) | `identity/passwordless.py`, `identity/telegram/`, `test_passwordless.py`, E2E `auth.spec.ts` |
| Telegram code ("yoki kod bilan") | Done, mock only | same |
| E-mail code sign-up and sign-in | Done (Mailpit locally) | same |
| SMS adapter behind disabled `auth_sms`; Google reserved (`auth_google` off) | Done | `platform/flags.py`, authz matrix rows return 404 |
| Identity model (AuthIdentity, AuthChallenge), no auto-linking, re-verification, last-method guard | Done | models, migrations 0005–0007, linking tests |
| Migration of existing accounts | Done | `0006_backfill_phone_identities` |
| Guardian invites by e-mail; export/erasure include sign-in methods | Done | `invitations.py`, `privacy.py`, tests |
| Bot module (webhook with secret / polling, uz/ru, notices, no ads) | Done | `run_telegram_bot`, `set_telegram_webhook`, `test_telegram_commands.py` |
| New sign-in page (logo, mascot, uz/ru, Telegram, e-mail, child login, privacy, help), login methods page | Done | `frontend/app/pages/login/index.vue`, `components/AuthPanel.vue`, `UstozjonMascot.vue` |
| Security tests (theft, CSRF, fixation, replay, brute force, concurrency, webhook spoofing, takeover, linking, enumeration, child/staff escalation) | Done | `test_passwordless.py`, SECURITY.md §8 |

Results (local, 2026-12-12, actual output): backend `pytest` **200 passed**; ruff, ruff format, mypy, import-linter,
bandit ("No issues identified"), pip-audit ("No known vulnerabilities found"), `makemigrations --check` clean;
web ESLint, typecheck, Vitest 5 + 5 passed; Playwright **12 passed** (uz + ru: sign-in page, e-mail sign-up and
sign-in, Telegram one-click, Telegram code, parent→child journeys, export). gitleaks: no leaks.
**Not verified:** real Telegram with a real bot token (needs the owner's bot; R-28).

## Known limitations
- Consent documents are **drafts, not legal text** (`is_legal_draft`), shown as such in the UI.
- SMS sign-up is off (`auth_sms`); when turned on in development it uses `MockSmsProvider` (Mailpit).
- Telegram is the mock provider by default (`[MOCK TELEGRAM]` mails in Mailpit); refused in production.
- Account recovery for parents who lose every sign-in method is support-assisted only (R-27).
- On `localhost` the two web apps share the API session cookie (R-23).
- Notifications are in-app only. Exports are JSON stored in the database for 7 days (F-05).
- Production blockers: real e-mail provider, real Telegram bot verification (R-28), web CSP, export encryption (R-26).
