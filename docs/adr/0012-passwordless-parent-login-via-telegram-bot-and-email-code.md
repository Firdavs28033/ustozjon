# ADR-0012: Passwordless parent sign-in via Telegram bot and e-mail code

- Status: **Accepted** (owner specification "Authentication Architecture Revision", 2026-12-12; implemented in
  Phase 1, PR #2)
- Supersedes: the parent part of OD-04 (phone + SMS OTP as the mandatory sign-up method)
- Unchanged: children (OD-05: username + 6-digit PIN, parent-device handoff, lockout), staff (e-mail + password +
  mandatory TOTP), consent, guardian relationships, sessions, RBAC

## Context

SMS delivery in Uzbekistan costs money per message and needs a contract and sender registration; no budget is
approved (BUDGET.md, $0). Parents in Uzbekistan use Telegram widely. The owner asked for a flow like a reference app
he showed (used only as a functional UX reference: no branding, colours, assets or promotional/urgency messages
copied): "Sign in with Telegram" (confirm in the bot, no code to type, "or with a code" fallback) and an e-mail
one-time code.

## Decision

Parents sign up and sign in without a password through any enabled method:

| Method | Flag | Default | How |
|---|---|---|---|
| Telegram one-click | `auth_telegram` | on | Deep link to the bot, explicit "Yes, sign in" button, browser exchanges the approved challenge |
| Telegram code | `auth_telegram_otp` | on | Same challenge; bot sends a 6-digit code on request; parent types it in the browser |
| E-mail code | `auth_email_otp` | on | 6-digit code to the address |
| SMS code | `auth_sms` | **off** | Existing Phase 1 phone + OTP + password sign-up, kept behind the flag (adapter `DisabledSmsProvider` until a provider and budget are approved) |
| Google | `auth_google` | **off** | Reserved; not implemented |

Phone + password sign-in for existing accounts keeps working (`/login/password`).

### Identity model

- `AuthIdentity(user, provider, subject_hash, subject_encrypted, verified_at, last_used_at)`. Unique
  `(provider, subject_hash)` (one account per Telegram account / e-mail) and `(user, provider)` (one of each per
  account). Subjects are stored as a keyed HMAC (lookup) plus Fernet ciphertext (display, export); never in clear.
- Telegram identities use the **numeric Telegram user id**, never the username. Telegram proves control of a
  Telegram account only: not a phone number, age or parental status. Parental consent stays a separate, explicit step.
- `AuthChallenge(kind, purpose LOGIN|LINK, status, token_hash, binding_hash, subject_hash/encrypted, code_hash,
  attempts, code_sent_at, expires_at, consumed_at, initiated_by)`.
- Accounts are never linked automatically on names, usernames or unverified e-mail. A method is added only by a
  signed-in parent who signed in within the last 10 minutes (`AUTH_RECENT_SECONDS`) and then proves the new method;
  a method already bound to another account is refused (`link_failed`). The last method cannot be removed.

### Security properties

- Challenge tokens: `secrets.token_urlsafe` (43 chars), stored hashed, single use, expire in 5 minutes.
- **Browser binding**: starting a challenge stores a random secret in the server-side session; only its keyed hash
  is on the challenge. Status, cancel and completion require the same session, so a stolen challenge id, deep link
  or code is useless in another browser (challenge theft, login CSRF, session swapping).
- Opening the bot never authenticates. The first Telegram account that opens the link claims it; other accounts
  cannot approve it. Approval needs an explicit button press. Group chats and bots are ignored.
- Completion runs under `SELECT … FOR UPDATE`; consumption is atomic (concurrent redemption yields one session).
  The session key is rotated at sign-in (fixation). Codes: 6 digits, hashed, max 5 attempts, 60 s resend cooldown.
- Rate limits per IP (start, verify), per e-mail address, and on the webhook. One generic error (`auth_invalid`)
  for every failure; e-mail start always answers the same way (no enumeration).
- Passwordless methods sign in PARENT accounts only; they never grant staff or student access.
- Webhook: `X-Telegram-Bot-Api-Secret-Token` checked with constant-time comparison; endpoint returns 404 when no
  secret is configured. Bot token only in server environment variables; never logged, never in git, never in URLs.
- Audit events for start, approval, cancel, sign-in, method added/removed. Login and method-change notices are sent
  to the parent's linked Telegram account. No advertising, promotional or urgency messages from the bot.

### Bot

`ustozjon.identity.telegram`: `/start <nonce>`, confirm, "with a code", cancel, code delivery, login and security
notices, Uzbek and Russian texts. Real API via the maintained `aiogram` client (MIT). Modes: verified webhook
(`set_telegram_webhook`) or long polling (`run_telegram_bot`, optional compose profile `telegram`).
`MockTelegramProvider` (development and tests) sends nothing to Telegram and writes `[MOCK TELEGRAM]` mails to
Mailpit; it is refused in production by the system check.

## Migration

1. Migration `0006` backfills a `PHONE` identity for every parent whose phone was verified by OTP. New SMS sign-ups
   (only if `auth_sms` is turned on) also get one.
2. Existing parents keep phone + password sign-in and add Telegram/e-mail under "Kirish usullari" (Login methods).
3. Guardian invitations now go by e-mail (`GuardianInvite.channel=EMAIL`, `recipient_hash`); acceptance needs a
   verified e-mail identity for that address. Phone invitations only while `auth_sms` is on.
4. Data export lists login methods (masked); erasure deletes identities and challenges.

There is no production data yet (Phase 1 is local only), so no live migration risk.

## Provider failure and recovery

- Telegram down or blocked: e-mail code remains; flags allow switching methods off without deploys.
- E-mail delivery failing: Telegram remains. Production needs an approved free or budgeted SMTP provider (open).
- Lost access to all methods: Phase 1 offers support-assisted recovery only (manual, documented in SECURITY.md);
  self-service recovery codes are a follow-up (R-27). Parents are encouraged to link two methods.

## Impact on Phase 1 acceptance criteria

AC "parent registers with phone OTP" becomes "parent registers with any enabled method"; E2E journeys sign up with
an e-mail code. Child login, consent, handoff, staff MFA, export/deletion ACs are unchanged (export/deletion
re-authentication accepts a recent sign-in instead of a password).

## Verification status

Automated tests cover the flows and attacks (backend `test_passwordless.py`, Playwright `auth.spec.ts` in uz and ru)
against the **mock** Telegram provider. **Real Telegram has not been tested**: that needs a bot created by the owner
(@BotFather, free), its token set only in the server environment, and a manual run through the flow.

## Consequences

- No per-message cost for parent sign-in.
- Accounts without a phone number: anything that later needs a verified phone must ask for it explicitly.
- More moving parts (bot process or public webhook URL) in production; covered by the deployment phase (OD-07).
