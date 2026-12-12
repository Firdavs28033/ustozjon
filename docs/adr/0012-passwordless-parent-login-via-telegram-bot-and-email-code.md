# ADR-0012: Passwordless parent login via Telegram bot and e-mail code

Status: **Proposed** (owner requested this login style on 2026-12-12; implementation timing to be confirmed).
Supersedes in part: OD-04 (parent phone + SMS OTP). Does not change OD-05 (child username + PIN).

## Context

The owner wants sign-in to work like a reference app he showed (screenshots, used only as a flow reference — no
branding, and **none of its urgency or promo messages**, which the owner's no-manipulation rule forbids):

1. **Telegram:** "Telegram orqali kirish" opens our bot through a deep link; the user taps **"Ha, kirish"**; the
   website signs in without typing a code. Fallback button: **"yoki kod bilan"**.
2. **E-mail:** enter e-mail → "Kod yuborish" → enter the one-time code.

Constraints: $0 budget (no paid SMS), child safety (children never use Telegram or e-mail login), staff MFA stays
mandatory (AC1-3), server-side enforcement, no secrets in git.

## Decision (proposed)

**Parents**
- **Primary: Telegram bot login (deep link).**
  1. Browser calls `POST /auth/telegram/start/` → server stores a login request (random 32-byte nonce, keyed hash
     only, 5-minute TTL, bound to the browser session) and returns `https://t.me/<bot>?start=<nonce>` (deep-link
     payload limit: 64 chars of `A–Z a–z 0–9 _ -`, per Telegram docs).
  2. The bot receives `/start <nonce>`, replies with a neutral message and an inline **"Ha, kirish" / "Yo‘q"**
     button (uz/ru by the user's Telegram language).
  3. On "Ha, kirish" the server marks the request approved for that Telegram user id. The waiting browser polls
     `GET /auth/telegram/status/` (or SSE later) and, when approved, gets a session (session rotation as today).
  4. **First sign-up** via Telegram asks once for the phone with Telegram's "share contact" button; the server
     accepts it only if the shared contact belongs to the same Telegram user. This gives a verified phone **for
     free** (replaces paid SMS) — needed for guardian invitations, which are bound to a phone.
- **Fallback: e-mail one-time code** (6 digits, keyed hash, 5 attempts, 5-minute TTL, same throttles as OTP today).
  Also used for parents without Telegram.
- **"yoki kod bilan"**: the bot can also show a 6-digit code to type on the website (for when the deep link does not
  return to the same browser, e.g. phone → laptop).
- Passwords become optional for parents. Sensitive actions (export, deletion — F-02) re-authenticate with a fresh
  Telegram confirmation or e-mail code instead of a password.

**Staff (Studio):** e-mail + password **and TOTP** stay (AC1-3). Optionally the first factor may later be an e-mail
code, but TOTP is never replaced by Telegram.

**Children:** unchanged — username + 6-digit PIN or parent-device handoff (OD-05). Telegram's minimum age and
child-privacy rules make it unsuitable for children.

## Security notes

- The bot token is a secret: environment variable only, never in git or the frontend; rotate via BotFather.
- Nonces are single use, short-lived, bound to the initiating browser session (prevents login CSRF / session
  fixation where an attacker gets a victim to approve the attacker's nonce: the approval only signs in the browser
  that started the request, and the bot message states which device/browser is asking).
- Webhook endpoint verifies Telegram's `X-Telegram-Bot-Api-Secret-Token`; in local dev the bot uses long polling
  (no public URL needed).
- Throttles per IP, per Telegram user and per e-mail; generic responses (no account enumeration).
- Telegram user id and verified phone are PII: keyed hashes for lookup, erased by the deletion workflow.
- Mock mode for tests and CI: `MockTelegramProvider` (refused in production like other mocks).

## Cost

Telegram Bot API: free. E-mail: free locally (Mailpit); production sending needs a provider decision (OD-16/OD-07,
budget approval). No paid SMS needed if Telegram contact sharing is accepted as phone verification.

## Consequences

- Removes the paid-SMS production blocker for parents (if the owner accepts Telegram phone verification).
- Adds a dependency on Telegram availability; e-mail code remains as fallback.
- Existing phone + password accounts keep working until migrated (link Telegram from the parent cabinet).

## Owner questions

1. Timing: separate PR after PR #2 is merged (recommended) or inside PR #2.
2. Is Telegram "share contact" acceptable as the parent's phone verification instead of SMS?
3. Keep phone + password login as a third option, or remove it?
