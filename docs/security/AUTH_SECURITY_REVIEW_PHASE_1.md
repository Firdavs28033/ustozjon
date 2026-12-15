# Authentication and authorization security review — Phase 1

Date: 2026-12-12. Scope: everything in PR #2 (identity, notifications, platform flags, core API layer, the two Nuxt
apps). Method: code read of every auth-relevant path against `docs/SECURITY.md` T1–T5, T10, T12, T13, T15, T18,
T19, T21, plus the automated evidence listed below. Reviewer: Claude Code (implementation assistant). An independent
review (ChatGPT, per OD-18) and a human review are still recommended before production.

This is not a penetration test and claims no compliance.

## 1. Summary

| Severity | Found | Fixed in PR #2 | Open |
|---|---|---|---|
| High | 0 | — | — |
| Medium | 3 | 2 (F-01, F-02) | 1 (F-03) |
| Low | 4 | 1 (F-04) | 3 |
| Production blockers (functional, not bugs) | 4 | — | 4 (P-1 … P-4) |

## 2. Findings

| ID | Severity | Finding | Status |
|---|---|---|---|
| F-01 | Medium | Per-IP throttles were DRF `AnonRateThrottle`, which **skips authenticated requests**. Signed-in endpoints (guardian invite create/accept, TOTP verify) were therefore unthrottled; guardian invites send an SMS each, so a signed-in parent could pump SMS. | **Fixed**: `IpThrottle` applies to every caller; new per-account `guardian_invite_user` (10/day) and `data_request_user` (10/hour, POST only). Regression test `test_signed_in_endpoints_are_throttled`. TOTP brute force was already bounded by account lockout. |
| F-02 | Medium | Export (contains child data) and irreversible deletion needed only an existing session (T3 asks for re-authentication on sensitive actions). | **Fixed**: `password` required on `POST /parent/data-requests/`; wrong password → 403 `reauth_failed`; password is removed before the idempotency fingerprint. Test `test_data_requests_require_the_current_password`. |
| F-03 | Medium | The two Nuxt apps send no Content-Security-Policy (the API sends a strict `default-src 'none'`). Vue escaping and the `no-v-html` lint reduce XSS risk, but CSP is the second line of defence (T4). | **Closed (Phase 2, PR #3)** — nonce-based CSP for both Nuxt apps, no `unsafe-eval`; Playwright regression tests (`docs/security/CSP.md`). |
| F-04 | Low | `SUPER_ADMIN` was an invitable role: a hijacked admin session could mint more admins by email. | **Fixed**: `SUPER_ADMIN` only via the server-side `create_staff_user` command; serializer and service both refuse it (`test_super_admin_role_cannot_be_invited`). |
| F-05 | Low | Ready exports are stored as JSON in PostgreSQL (plaintext at the application layer) for up to 7 days; cleared on expiry and on erasure. | **Closed (Phase 2, PR #3)** — AES-256-GCM with HKDF-derived per-key-id keys from `DATA_EXPORT_KEYS` (outside repo and DB), AAD binds request + requester; rotation and expiry documented in SECURITY.md. |
| F-06 | Low | A pending guardian-invite token is kept in `sessionStorage` so it survives the login redirect; on a shared device it lingers until used, invalid, or the tab closes. Token is useless without the invited phone's account. | Accepted for MVP; documented. |
| F-07 | Low | Anyone who knows a child's username can trigger the 15-minute PIN lockout (availability, not confidentiality). Mitigated by per-IP throttle and parent notification. | Accepted; revisit with OD-17 progressive challenges if abused. |

## 3. Controls verified (with evidence)

| Area | Control | Evidence |
|---|---|---|
| T1 IDOR | UUIDv7 public IDs; querysets scoped to the actor; other families' objects → 404; default-deny permission | `backend/tests/test_authz_matrix.py` covers **every URL × method** (fails if one is missing), incl. all new guardian, data-request, notification and staff-invite endpoints |
| T2 auth abuse | OTP 6 digits, 5 attempts, 5-min TTL, keyed hashes; per-IP + per-phone throttles; generic errors; Argon2 | `identity/tests/test_flows.py`, F-01 fix |
| T3 takeover | Session rotation on login and after MFA; revocable sessions; staff TOTP mandatory with replay protection and encrypted secret; 30-min staff idle timeout; PIN lockout; suspended accounts refused at login and in `get_user` | `test_staff_cannot_reach_studio_without_mfa`; browser smoke: invited teacher gets 403 from Studio API before MFA |
| T5 CSRF | Django CSRF on all unsafe methods; SameSite=Lax | `test_csrf_enforced_for_unsafe_methods` |
| T10 secrets | No secrets in repo or bundles; tokens only in URL fragments (never sent to servers/logs) and stored as keyed hashes | gitleaks clean; `invitations.py` |
| T12/T13 linking | Guardian invites: primary parent only, bound to the invited phone (hash), consent required, link stays `PENDING_INVITE` until the primary approves, max 4 guardians, every step audited and notified | `identity/tests/test_invitations.py`; browser smoke: second parent sees 0 children before approval, 1 after |
| T15 idempotency | Data requests require `Idempotency-Key`; notification consumers dedupe on `(recipient, kind, event)` | `test_privacy.py`, `test_notifications.py` |
| T18 logs | JSON logs with PII scrubbing; mock SMS logs only masked numbers | `core/tests/test_core.py` |
| T19 deletion | 14-day grace with suspension, cancel, anonymization of every `pii_fields` column, sessions/MFA/handoffs removed, links revoked, export cleared; consent withdrawal suspends children who would be left without a consenting guardian | `identity/tests/test_privacy.py` |
| T21 insider | Staff invites only by SUPER_ADMIN with MFA; export downloads audited | authz matrix rows `studio-staff-invites*`, `parent-data-request-download` |

## 4. Production blockers found by this review (not defects in Phase 1 scope)

- **P-1** Parent password reset is no longer needed for new parents (passwordless, ADR-0012); legacy phone + password
  accounts can add Telegram or e-mail. Self-service recovery for parents who lose every method is open (R-27).
- **P-2** E-mail goes to Mailpit locally and Telegram is a mock; a production e-mail provider and a real-bot test
  (R-28) are needed. SMS stays off (`auth_sms`).
- **P-3** Consent texts are drafts (`is_legal_draft`); retention of consent and audit records after erasure needs
  legal review (SECURITY §6).
- **P-4** F-03 (web CSP) and F-05 (export encryption) must be closed before public deployment.

## 5. Automated security checks (this PR)

Bandit, Semgrep (CI only; registry blocked in the build sandbox), gitleaks, pip-audit, `pnpm audit`, ruff, mypy
strict, import-linter (module boundaries). None were disabled. Results are reported in `docs/PHASE_1_STATUS.md`.

## 6. Addendum — authentication revision (ADR-0012, 2026-12-12)

Reviewed the passwordless flows against the owner's threat list; mitigations and tests are in SECURITY.md §8.
Findings during implementation:

| ID | Severity | Finding | Status |
|---|---|---|---|
| F-08 | Low | Semgrep `nan-injection`: session timestamps were read with `float()`. Session data is server-side, but the values are now stored and checked as `int`. | **Fixed** |
| F-09 | Medium | Guardian invites were bound to a phone, which passwordless parents do not have; matching on the unverified profile e-mail would allow takeover. | **Fixed**: invites by e-mail, accepted only with a verified e-mail `AuthIdentity` (`test_guardian_invite_by_email`). |
| F-10 | Low | Re-authentication for export/deletion now accepts a sign-in within 10 minutes (passwordless parents have no password). A stolen fresh session can request an export. | Accepted: window is short; export download is audited and only for the requester; export encryption (F-05) closed in Phase 2. |
| F-11 | Info | GitGuardian flags `("LOGIN", "Login")` model choices in migration 0005 as an "Authentication Tuple" (incident 43108143). These are enum labels, not credentials. | False positive; documented in `GITGUARDIAN_INCIDENTS.md`. |
