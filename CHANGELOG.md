# Changelog

All notable changes to this project are documented here. Format based on Keep a Changelog.

## [Unreleased] — Phase 2: Ustozjon Studio and Course CMS (PR #3)
### Security
- Nonce-based Content-Security-Policy for both Nuxt apps (F-03 closed, `docs/security/CSP.md`).
- Data exports encrypted at rest with AES-256-GCM and an external key ring `DATA_EXPORT_KEYS` (F-05 closed).
### Added
- `cms` module: Subject → Course → Module → Topic → Lesson, topic prerequisites, lesson type registry, lesson
  versions, per-locale translations with Draft → In review → Approved → Published → Archived, rollback, OUTDATED
  detection, append-only workflow journal, private image media (re-encoded).
- Studio teacher UI: structure tree with ordering and drag and drop, rich-text editor (formulas, images, callouts),
  side-by-side translation, previews, review queue, version history and diff.
- Student pages: course list, course outline, lesson reader in the selected language.
- Shared packages `@ustozjon/web-security` (CSP) and `@ustozjon/content-renderer` (whitelist renderer, lazy KaTeX).
- Playwright: 15-step CMS journey (uz + ru) with axe and CSP checks; i18n test for missing keys.
- OD-29 evaluation (`docs/research/OBJECT_STORAGE_EVALUATION.md`).
### Changed
- compose: named `media` volume; `DATA_EXPORT_KEYS` and `MEDIA_PRIVATE_ROOT` settings.

## Phase 1, part 3: authentication revision (same PR #2, ADR-0012)
### Decided
- OD-04 revised and approved: passwordless parent sign-in (Telegram one-click, Telegram code, e-mail code); SMS
  sign-up behind the disabled `auth_sms` flag; Google reserved.
### Added
- `AuthIdentity` / `AuthChallenge`, flags `auth_telegram`, `auth_telegram_otp`, `auth_email_otp`, `auth_sms`,
  `auth_google`; Telegram bot module (aiogram; webhook with secret or polling; mock provider in development).
- Sign-in page with mascot, login methods page, privacy and help pages; guardian invites by e-mail.
- Security, integration and Playwright tests (uz + ru).
### Changed
- Export/deletion re-authentication: password or a sign-in within the last 10 minutes.
- Legacy phone + password sign-in moved to `/login/password`; phone sign-up to `/register/phone` (only with `auth_sms`).
### Not verified
- Real Telegram with a real bot token (R-28).

## Phase 1, part 2 (same branch and PR #2)
### Decided
- OD-18 approved: team roles (Firdavs — founder/CTO/architect; head teacher — methodology and content owner;
  Claude Code — implementation; ChatGPT — independent review); flexible targets: closed beta March 2027,
  nationwide launch April–May 2027.
- OD-09 approved: original SVG mascot + CSS animations for MVP, lazy-loaded Lottie Light later; Rive and Three.js
  deferred; renderer-independent `UstozjonMascot` component when a phase needs it.
### Added
- Phase 1 report (`docs/PHASE_1_REPORT.md`) and GitGuardian incident record (`docs/security/GITGUARDIAN_INCIDENTS.md`).
- 209 Uzbekistan districts as reference data (UNVERIFIED against SOATO) with an idempotent loader.
- Guardian invitations (phone-bound, primary approval), staff invitations (SUPER_ADMIN + MFA, single use),
  account/child data export and deletion with a 14-day grace period, `notifications` module with in-app parent
  notifications from domain events.
- Parent pages: guardians, guardian-invite acceptance, notifications, data and privacy. Studio: staff invites,
  invitation acceptance.
- Localization verification tests (backend catalogs, web catalogs vs. backend error codes, apostrophe rule).
- Lighthouse report, mascot technology evaluation, authentication/authorization security review.
### Security
- Per-IP throttles now also apply to signed-in users (F-01); per-parent limits on invitations and data requests.
- Current password required for export and deletion requests (F-02). `SUPER_ADMIN` can no longer be invited (F-04).
### Changed
- Nuxt apps serve pre-compressed assets (JS 299 KB → 94 KB on the wire for the entry chunk); default page titles.

## Phase 1, part 1 (branch `claude/project-thread-ry2snp`, PR #2)
**Status (2026-12-12): Phase 1 started with the owner's approval. Local development only; no spending.**
### Decided
- OD-04 parent phone + OTP (mock SMS sink in dev), OD-05 child username + 6-digit PIN with parent-device handoff,
  OD-08 self-hosted Nunito (OFL), OD-16 free/self-hosted error tracking only, OD-17 throttles without third-party
  CAPTCHA — all approved by the owner on 2026-12-12.
### Added
- Monorepo: `backend/` (Django 5.2 LTS), `frontend/` (student + parent, Nuxt 4.6), `studio/` (Nuxt 4.6),
  `packages/design-tokens`, `compose.yaml`, GitHub Actions CI.
- Backend modules `core` (Problem Details, audit log, outbox, idempotency, request IDs, security headers, PII log
  scrubbing, mock-provider guard), `platform` (feature flags, 404 when disabled), `geo` (regions), `identity`
  (parent OTP registration, versioned consent, child profiles, PIN login with lockout, handoff login, sessions,
  staff TOTP MFA, RBAC).
- Authorization matrix test over every endpoint and method; Playwright journey (uz and ru).
- `docs/DEVELOPMENT.md`, `docs/PHASE_1_STATUS.md`; ADR-0009 updated with tested versions.
### Changed
- MinIO removed from the Phase 1 stack (community images retired upstream); object storage decided in Phase 2 (OD-29).

## Phase 0 (branch `phase-0/discovery`) — merged 2026-12-12 (PR #1)
**Status (2026-12-12): Phase 0 approved by the owner and merged.**
### Decided
- OD-21 palette (Design Package v1), OD-24 hierarchy (Subject → Course → Module → Topic → Lesson), OD-25 MVP subjects
  (verified official spec subjects only), OD-28 no Library in MVP. Design conflicts: 14 resolved, 0 open.
### Added
- Product requirements, feature inventory (66 features: 33 P0, 21 P1, 8 P2, 4 P3) and traceability matrix.
- Technical specification with dependency version policy; architecture with 11 proposed ADRs.
- Initial database schema, API contract outline and authorization matrix.
- Bilingual content architecture, design system (with measured color contrast), gamification and ranking rules.
- AI tutor architecture and policy; video and live classroom architecture.
- Security threat model, child safety policy, content policy, test strategy.
- Phased roadmap with acceptance criteria, deployment plan, budget (zero approved, zero spent).
- Risk register, open decisions register, exam source log, cross-review log, Phase 0 report.
- CLAUDE.md with the owner's permanent engineering rules.
- Repository ignore rules.
- Design package v1 review: adopted tokens/layout/motion rules, screen specs (`docs/design/UI_SCREENS.md`),
  conflicts and accessibility findings (`docs/design/DESIGN_PACKAGE_REVIEW.md`), OD-21…OD-28, R-21.
- Owner design decisions (2026-12-12) applied across PRD, design system, gamification, child safety, roadmap and
  traceability; asset provenance inventory (`docs/design/ASSET_PROVENANCE.md`); conflict resolution status;
  analysis of OD-21…OD-28; second cross-review.
### Changed
- FR-243 (pricing) priority P0 → P1; F-61 phase set to 12; placeholder text color `#514B68`.
### Notes
- No application code in Phase 0; nothing deployed; no spending.
