# Ustozjon — Security Design and Threat Model

Status: Draft (Phase 0). Security acceptance criteria (SAC) below are binding for the phase that implements each area.
This document makes **no claim of legal or regulatory compliance**.

## 1. Assets
| Asset | Sensitivity |
|---|---|
| Child profiles, learning history, AI transcripts | **High** (minors' personal data) |
| Parent identity (phone, e-mail, name), consent records | High |
| Staff accounts (content and admin power) | High |
| Answer keys, rated item pools, exam snapshots | High (integrity of ratings/mock exams) |
| Ledgers (XP, U-Coin, rating), payment events | High (integrity) |
| Provider API keys, signing keys, DB credentials | Critical |
| Published content | Medium (IP of owner/teachers) |

## 2. Trust boundaries
Browser (child/parent) ↔ Nginx ↔ Django API; Studio browser (separate origin) ↔ API; API ↔ PostgreSQL/Redis
(private network); workers ↔ object storage; workers ↔ external providers (LLM, speech, payments) over TLS;
payment provider → webhook endpoint (untrusted until verified).

## 3. Threat model (STRIDE-oriented)

| # | Threat | Example | Controls | SAC (verified by) |
|---|---|---|---|---|
| T1 | **Broken access control / IDOR** | Parent changes `child_id` in URL to read another child | UUID public IDs; object policies on every view; default-deny; queryset scoping by actor | SAC-1: parametrized authz test matrix for every endpoint (TEST_STRATEGY §4) passes; no endpoint without explicit permission class (CI check) |
| T2 | Authentication abuse | Credential stuffing, OTP brute force, SMS pumping, e-mail bombing, Telegram challenge flooding | Throttles per IP/phone/account; OTP 6 digits, 5 attempts, 5-min TTL; generic responses; CAPTCHA-free challenge escalation [OPEN OD-17]; Argon2 password hashing; breached-password check offline list | SAC-2: rate-limit tests; enumeration tests |
| T3 | Account takeover | Session theft, SIM swap, weak child PIN | HttpOnly/Secure cookies, session rotation on login, list/revoke sessions, staff MFA (TOTP) mandatory, re-auth for sensitive actions, child PIN lockout + parent notification | SAC-3: staff cannot reach Studio without MFA; session fixation test |
| T4 | XSS | Malicious lesson content, nickname with script | Structured JSON content + whitelist renderer (ADR-0011); KaTeX `trust:false`; Vue auto-escaping, `v-html` banned by lint; strict CSP (no inline scripts, nonces); Trusted Types where supported | SAC-4: CSP header test; lint rule; XSS payload corpus test on renderers |
| T5 | CSRF | Forged POST from another site | Django CSRF + SameSite=Lax; Studio separate origin and cookie | SAC-5: unsafe methods without token rejected |
| T6 | Injection (SQL, template, command) | Raw SQL in reports, FFmpeg args | ORM/parameterized queries only; no shell=True; FFmpeg args built as lists; Bandit + Semgrep in CI | SAC-6: SAST clean of high findings |
| T7 | SSRF | URL import of images, webhook callbacks, AI tools fetching URLs | No server-side fetch of user-supplied URLs at MVP; if added: allowlist + egress proxy blocking private ranges | SAC-7: no URL-fetch features without review |
| T8 | Unsafe file uploads | Polyglot files, zip bombs, malicious video | Presigned upload to quarantine; size limits; magic-byte checks; ClamAV; ffprobe; transcoding sandbox without network; images re-encoded; served from separate domain with `Content-Disposition` and no-sniff | SAC-8: upload test corpus rejected |
| T9 | Dependency vulnerabilities | Compromised npm/PyPI package | Lock files with hashes; `pip-audit`, `npm audit`/OSV-Scanner in CI; Dependabot/Renovate; minimal deps | SAC-9: no known high/critical vulns at release (or documented exception) |
| T10 | Secret leakage | API key in git or frontend bundle | `.env` ignored; gitleaks in CI and pre-commit; secrets only server-side; frontend env limited to public config; separate keys per env; rotation runbook | SAC-10: gitleaks clean; bundle scan for key patterns |
| T11 | **AI prompt injection** | Child or content tells AI to reveal system prompt or give answers to rated test | AI_POLICY §3; AI not available during rated attempts; no side-effect tools; output schema validation | SAC-11: red-team prompt suite (uz/ru) passes thresholds |
| T12 | **Child data exposure** | Leaderboard reveals real name/school; logs contain child text | Pseudonyms with moderation; no real names on public surfaces; small-scope board protection; log scrubbing; least-privilege SUPPORT | SAC-12: public endpoints return no PII fields (schema test); log scrubbing test |
| T13 | **Unauthorized parent-child linking** | Stranger links to a child | Links only by creating parent or invite approved by primary parent; support cannot link; all link events audited and notified to existing parents | SAC-13: link tests incl. invite replay/expiry |
| T14 | **Ranking manipulation** | Bots, multi-accounts, answer sharing | GAMIFICATION §8 | SAC-14: anomaly signals generated in tests; rated pools never return keys |
| T15 | **Duplicate reward events** | Retry/double-click grants XP twice | Idempotency keys; unique constraints; outbox idempotent consumers | SAC-15: concurrency tests (parallel requests) produce exactly one ledger row |
| T16 | **Payment webhook attacks** | Forged "paid" webhook, replay | Verify provider signature per official docs; amount/currency/order match; unique(provider_event_id); state machine; never trust client-side "success" | SAC-16: forged/replayed webhook tests (Phase 8) |
| T17 | DoS / resource exhaustion | Expensive AI calls, large uploads, heavy queries | Throttles; quotas; pagination caps; query timeouts (`statement_timeout`); queue isolation; Nginx limits; AI global budget cap | SAC-17: load test shows graceful 429s |
| T18 | Privacy-violating logs | Phone numbers, AI transcripts in logs | Structured logging with scrubbing filter; no request bodies logged; IP hashed in audit | SAC-18: unit tests for scrubber |
| T19 | Retention/deletion failure | Deleted child still in backups/analytics | Deletion workflow (CHILD_SAFETY §6); backup roll-off documented; analytics only on pseudonymous IDs | SAC-19: deletion test removes/anonymizes all `pii=True` fields |
| T20 | Backup and recovery failure | Ransomware, operator error | Encrypted off-site backups; PITR (WAL archiving); restore drills; separate backup credentials | SAC-20: documented restore drill meets RPO/RTO targets (Phase 9) |
| T21 | Insider misuse | Staff browsing children's data | Least privilege; audit of every staff read of child data; periodic access review | SAC-21: audit events present for staff reads |
| T22 | Content integrity | Unreviewed or malicious content published | Workflow with reviewer ≠ author; immutable published versions; audit | SAC-22: self-approval rejected |

## 4. Security controls in CI (Phase 1 onward)
`ruff` + `bandit` (Python), `semgrep` (OWASP ruleset), `pip-audit`, `npm audit`/`osv-scanner`, `gitleaks`,
`eslint-plugin-vue` (no `v-html`), OpenAPI diff, authz matrix tests, container image scan (Trivy) when images exist.
DAST (OWASP ZAP baseline) against staging in Phase 9.

Reviews: Phase 1 authentication/authorization review — [`security/AUTH_SECURITY_REVIEW_PHASE_1.md`](security/AUTH_SECURITY_REVIEW_PHASE_1.md).

## 5. Secure defaults (Django)
`DEBUG=False` outside dev; `SECURE_*` headers, HSTS (after domain is stable), `X-Content-Type-Options`,
`Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` (camera/mic/geolocation off by default),
`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, admin (`/django-admin/`) disabled or IP-restricted in production —
Studio replaces it.

## 6. Regulatory items requiring qualified legal review [OPEN — no compliance is claimed]
1. **Uzbekistan Law "On Personal Data" (ZRU-547, 2019)** and amendments, including the localization rule introduced
   in 2021 and the **March 2026 amendments** that, per news reports, relax cross-border storage for most data while
   keeping localization for biometric/genetic data and certain telecom-subscriber data
   ([DLA Piper summary](https://www.dlapiperdataprotection.com/?c=UZ&t=law),
   [Kun.uz, 2026-03-28](https://kun.uz/en/news/2026/03/28/uzbekistan-amends-personal-data-law-to-facilitate-global-payment-systems),
   [Kun.uz on approved countries, 2026-08](https://kun.uz/en/news/2026/08/04/uzbekistan-approves-49-countries-for-simplified-personal-data-transfers)).
   Lawyer must confirm: where Ustozjon's databases may be hosted; whether processing through foreign AI/speech
   providers is a cross-border transfer and what conditions apply; database registration with the State Register of
   Personal Databases.
2. Rules on consent for processing minors' data and the age/representation of children by parents.
3. Consumer protection and distance-selling rules for subscriptions; refund policy.
4. Advertising and marketing to children; use of the term "Presidential Schools" in marketing (trademark/naming).
5. Payment provider (Click, Payme) merchant contract terms and webhook security requirements.
6. Terms of each AI/speech provider for services used by minors, data retention, and training use.
7. Copyright: teacher content ownership (contracts with IP assignment), licensed fonts/illustrations/mascot.
8. Education licensing requirements, if any, for online preparation services.
9. If users from other jurisdictions are accepted (e.g. Russian-speaking users abroad), applicability of foreign laws
   (GDPR, COPPA-like rules) — default: serve Uzbekistan only at launch [PROPOSED].

## 7. Incident response (outline, finalized Phase 9)
Severity levels; on-call owner; containment runbooks (key rotation, session revocation, flag kill-switches for AI,
payments, uploads); notification duties per legal advice; post-incident review.

## 8. Passwordless parent authentication (ADR-0012)

| Threat | Mitigation | Test |
|---|---|---|
| Challenge theft / login CSRF / session swapping | Challenge bound to a secret in the initiating browser's server-side session; other browsers get `auth_invalid` | `test_challenge_is_bound_to_the_browser`, E2E |
| Session fixation | Session key rotated at sign-in | `test_session_rotates_on_sign_in` |
| Replay | Single use; status `CONSUMED`; atomic `SELECT … FOR UPDATE` | replay and concurrency tests |
| Code brute force | 6 digits, hashed, 5 attempts, 5-minute expiry, per-IP verify throttle, resend cooldown | attempt-limit tests |
| Opening the bot = sign-in | Never: explicit confirm button required; only the claiming Telegram account can approve | `test_opening_bot_alone_does_not_authenticate` |
| Webhook spoofing | Secret header, constant-time compare, 404 if unconfigured | webhook tests |
| Account takeover by linking | Linking needs a sign-in within 10 minutes and proof of the new method; identities unique per account | linking tests |
| Enumeration | Same response for every e-mail address; generic errors | enumeration test |
| Staff / child escalation | Passwordless methods sign in PARENT accounts only | staff/student tests |
| Bot token leak | Token only in server env, never logged; gitleaks + GitGuardian in CI | CI |

Telegram does not prove phone ownership, age or parental status. Account recovery in Phase 1 is support-assisted
only (staff verify the parent through another linked method or the children's data they can describe; no
self-service recovery yet, R-27). Parents are encouraged to link two methods.

## 9. Phase 2 controls: web CSP, export encryption, course content and media

**Web CSP (F-03, closed).** Both Nuxt apps send a per-response nonce policy without `unsafe-eval` or broad
allowlists; details, exceptions (`style-src 'unsafe-inline'`) and tests in [`security/CSP.md`](security/CSP.md).

**Data export encryption (F-05, closed).**
- Ready exports are stored only as AES-256-GCM ciphertext (`DataRequest.export_ciphertext`, magic `UZX1`, random
  96-bit nonce). The key is derived with HKDF-SHA256 from the entry of `DATA_EXPORT_KEYS` named by
  `export_key_id`; associated data binds the request id and the requester id, so a blob moved to another request
  fails authentication.
- Keys live only in the server environment (`DATA_EXPORT_KEYS="kid:secret,…"`; never in git or the database).
  System checks refuse a malformed ring (E010) and placeholder or < 32-character secrets in production (E011).
- **Rotation:** put the new key first (it encrypts), keep old ids until every export made with them has expired
  (7 days), then remove them. An export whose key was removed reads as `410 export_unavailable` and is audited.
- **Access:** only the requesting parent can download (object policy + recent re-authentication for the request);
  every download and every unreadable export is audited. **Expiry/deletion:** ciphertext is cleared on expiry, on
  account erasure (parent and child) and by the scheduled cleanup.

**Course content (Phase 2).**
- Lesson bodies are validated JSON documents (ADR-0011: node/mark whitelist, size/depth limits, forbidden LaTeX
  commands, images only by asset id). Both apps render them with the shared whitelist renderer
  (`packages/content-renderer`): no HTML strings, KaTeX `trust: false`, lazy-loaded. XSS corpus tests cover the
  validator and the renderer.
- Workflow rules are enforced on the server: per-role permissions, reviewer ≠ author/last editor, only reviewed and
  non-outdated translations of implemented types can be published, published rows are immutable, every transition
  is in the append-only `WorkflowTransition` journal and the audit log.
- The student API returns only live revisions of fully published paths, never another language in place of the
  requested one, and never placeholder lesson types.

**Media (T8).** Uploads are content-sniffed (PNG/JPEG/WebP only), limited to 5 MB and 25 MP, verified and
re-encoded with Pillow (EXIF and polyglot payloads dropped), stored under random keys in a private directory with
no public URL (OD-29: local filesystem adapter). Images are served only through authorized views with
`X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; sandbox` and private caching;
students only get images used by a visible live lesson.
