# Phase 1 — status

Started 2026-12-12 with the owner's approval. Local development environment only. Spending: 0.
This file tracks acceptance criteria (ROADMAP §Phase 1) and is replaced by a Phase 1 report at the end of the phase.

## Part 1 (PR #2, branch `claude/project-thread-ry2snp`)

| Criterion | Status | Evidence |
|---|---|---|
| AC1-1 `docker compose up` from a clean clone, no paid services | Met locally; CI job `e2e` re-verifies on GitHub | `compose.yaml`, `docs/DEVELOPMENT.md` |
| AC1-2 Parent registers (mock OTP), consents, creates child; child logs in; uz and ru | Met | `identity/tests/test_flows.py`, `frontend/tests/e2e/parent-child-journey.spec.ts` (uz + ru) |
| AC1-3 Staff cannot reach Studio API without TOTP MFA | Met | `test_staff_cannot_reach_studio_without_mfa`, authz matrix row `studio-whoami` |
| AC1-4 Authz matrix for every endpoint | Met | `backend/tests/test_authz_matrix.py` (fails CI if a URL or view method has no entry) |
| AC1-5 Flags enforced server-side, disabled → 404 | Met | `platform/tests/test_flags.py` |
| AC1-6 i18n key parity, raw-string lint, uz default verified by E2E | Met | `tests/unit/i18n.test.ts` (both apps), ESLint `no-raw-text`, E2E "Uzbek (Latin) is the default language" |
| AC1-7 CI: ruff, mypy, bandit, semgrep, pip-audit, npm audit, gitleaks, pytest, vitest, Playwright | Workflow written; first green run pending on PR #2 | `.github/workflows/ci.yml`. Locally run: all except Semgrep (registry blocked in the build sandbox) |
| AC1-8 Lock files pinned; ADR-0009 updated | Met | `backend/uv.lock`, `pnpm-lock.yaml`, ADR-0009 "Phase 1 result" |
| AC1-9 Mock providers refused in production | Met | `core/tests/test_core.py` (runtime loader + system check `ustozjon.E001`) |
| AC1-10 Tokens with verified contrast; text language selector; no flags | Met | `packages/design-tokens` (22 measured pairs), `LanguageSwitcher.vue` |

Security controls in this part: T1 (UUIDv7 public IDs, queryset scoping, 404 for other families' children, authz
matrix), T2 (throttles per IP/phone, OTP 6 digits / 5 attempts / 5 min, hashed OTP and phone, generic errors, Argon2),
T3 (session rotation on login and MFA, revocable sessions, PIN lockout + `identity.account_locked` event, staff
30-min idle timeout, encrypted TOTP secrets, TOTP replay protection), T4 (no `v-html` lint, strict API CSP),
T5 (CSRF on unsafe methods, SameSite=Lax), T10 (gitleaks clean, no secrets in repo or frontend), T18 (JSON logs with
PII scrubbing, IP hashing in audit/consent).

## Remaining Phase 1 work (next part)
- F-09 districts: reviewed district list as data (only the 14 regions are loaded now).
- F-11 base: account export and deletion workflow (flag `data_requests`, off).
- F-06: staff invitation flow (staff accounts are currently created by an operator command).
- Guardian invite (`guardian_invites`, off); parent notification delivery for PIN lockout (event already emitted).
- Native-speaker review of uz/ru strings (R-22); Lighthouse budget check; mascot technology spike (OD-09).
- OD-18 (team size, timeline) from the owner.

## Known limitations
- Consent documents are **drafts, not legal text** (`is_legal_draft`), shown as such in the UI.
- SMS is a mock (`MockSmsProvider`): codes go to the local Mailpit inbox; it cannot run in production.
- On `localhost` the two web apps share the API session cookie (R-23).
