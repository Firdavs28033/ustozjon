# Ustozjon — Phased Implementation Roadmap and Acceptance Criteria

Status: **Phase 0 approved and merged (PR #1) on 2026-12-12. Phase 1 started on 2026-12-12 with the owner's explicit approval.** **Each phase starts only after explicit owner approval** [CONFIRMED]. **Team and
targets (OD-18, approved 2026-12-12):** Firdavs — founder, CTO and system architect; his sister — head teacher and
content owner; Claude Code — primary implementation; ChatGPT — independent architecture/security review. Flexible
planning targets, not strict deadlines: **closed beta March 2027**, **nationwide launch April–May 2027**.

Every phase also inherits the **Definition of Done** (master prompt §14): agreed acceptance criteria met, relevant
automated tests pass, security checks executed, docs updated, localization verified, limitations and mocks
documented, no secrets/private data committed, costs within approved budget, phase report prepared.

Feature IDs refer to [`governance/FEATURE_INVENTORY.md`](governance/FEATURE_INVENTORY.md).

---

## Phase 0 — Discovery, architecture and documentation — ✅ Approved by owner 2026-12-12 (PR #1 merged 2026-12-12)
- **Scope:** all documents listed in master prompt §11; research of official exam sources, regulation and package
  versions; no application code.
- **Acceptance criteria:**
  - AC0-1 All 17 required documents exist and are internally consistent (cross-review log in `governance/CROSS_REVIEW.md`).
  - AC0-2 ADRs, traceability matrix, feature inventory with P0–P3 totals, risk register, open decisions register,
    phase acceptance criteria, threat model and test coverage plan exist.
  - AC0-3 Every requirement labelled CONFIRMED / PROPOSED / OPEN / UNVERIFIED where relevant.
  - AC0-4 BUDGET.md shows zero approved and zero actual spending.
  - AC0-5 Work on branch `phase-0/discovery`, PR opened, not merged.
- **Dependencies:** none. **Deliverables:** docs, PR, Uzbek summary report.
- **Out of scope:** any code, infrastructure, purchases. **Rollback:** close PR / revert docs.

## Phase 1 — Foundation, localization, authentication, CI/CD, dev environment
- **Scope:** F-01–F-11. Monorepo skeleton (backend, frontend, studio, packages, infra); Docker Compose dev
  environment (PostgreSQL, Redis, MinIO, Mailpit-style local mail/SMS sink); Django project with `core`, `identity`,
  `geo`, `platform`; parent registration, child profiles, child login (per OD-05), consent, sessions, staff MFA,
  RBAC + object policies, audit log, feature flags; Nuxt student app and Studio shells with i18n (uz default, ru);
  design tokens; GitHub Actions CI (lint, types, tests, security scans); version spike (ADR-0009 finalization).
- **Acceptance criteria:**
  - AC1-1 `docker compose up` brings up a working dev stack from a clean clone with documented commands; no paid services.
  - AC1-2 Parent can register with any enabled method (Telegram or e-mail code per ADR-0012; Telegram is a mock in dev, clearly labelled), accept consent, create child; child can log in; all in uz and ru.
  - AC1-3 Staff cannot access Studio API without TOTP MFA.
  - AC1-4 Authz matrix tests exist for every endpoint and pass.
  - AC1-5 Feature flag service enforced server-side with tests (disabled → 404).
  - AC1-6 i18n: catalogs have identical keys; lint forbids raw strings; Uzbek Latin default verified by E2E.
  - AC1-7 CI runs ruff, mypy, bandit, semgrep, pip-audit, npm audit/osv, gitleaks, pytest, vitest, Playwright smoke — all green.
  - AC1-8 Lock files pinned; ADR-0009 updated with tested versions.
  - AC1-9 Mock providers refuse to load in production mode (test).
  - AC1-10 Design tokens implemented with verified contrast for all control states (DESIGN_PACKAGE_REVIEW §4.1);
    language selector uses text labels `O‘zbekcha` / `Русский`; no flags or state imagery.
- **Status:** in progress (started 2026-12-12), implementation complete on branch `claude/project-thread-ry2snp`
  (PR #2, not merged): monorepo, Docker dev stack, core/platform/geo/identity/notifications, districts, guardian and
  staff invitations, data export/deletion, parent notifications, Nuxt student app and Studio, CI, Lighthouse check,
  mascot evaluation, auth security review. CI green on HEAD `3e85bd7` (run 48935701036). Final report:
  [`PHASE_1_REPORT.md`](PHASE_1_REPORT.md). Awaiting the owner's explicit merge approval. Progress per AC is in
  [`PHASE_1_STATUS.md`](PHASE_1_STATUS.md).
- **Start conditions:** met — owner's start approval ✅ (2026-12-12); OD-04, OD-05, OD-08, OD-16, OD-17, OD-18 ✅ approved
  2026-12-12.
- **Environment:** local development environment only (Docker Compose on developer machines, GitHub Actions CI).
  No staging or production resources; OD-07 (production hosting) remains a later-phase decision.
- **Implementation plan:** (1) repo skeleton + CI; (2) Docker dev stack; (3) core/platform; (4) identity + consent;
  (5) frontend shells + i18n + tokens; (6) E2E smoke; (7) docs update.
- **Tests:** unit, integration, authz matrix, E2E journeys 1, 6, 7.
- **Security:** T1–T5, T10, T18 controls implemented; threat model updated.
- **Deliverables:** running dev stack, CI, auth flows, updated docs, phase report.
- **Out of scope:** content CMS, learning features, real SMS provider (mock sink only), deployment to cloud.
- **Rollback:** feature branches; no production; migrations reversible.

## Phase 2 — Ustozjon Studio, Course CMS, translation management, publishing
- **Status (2026-12-15): implemented on PR #3, awaiting the owner's review and merge approval.** Report:
  [`PHASE_2_REPORT.md`](PHASE_2_REPORT.md). Only TEXT lessons are implemented; QUIZ/INTERACTIVE stay placeholders
  until their engines (Phases 4/5, R-29).
- **Scope:** F-12–F-17. Content hierarchy, lesson types registry (TEXT, QUIZ, INTERACTIVE), structured editor with
  KaTeX, per-locale translation workflow, versioning/diff/restore, publishing, image media library.
- **Acceptance criteria:**
  - AC2-1 Teacher creates a course to lesson level in Studio without code changes.
  - AC2-2 Workflow transitions enforced server-side; reviewer ≠ author; published versions immutable.
  - AC2-3 Changing source locale marks other translation OUTDATED; cannot publish outdated.
  - AC2-4 Student API never returns unpublished content or another locale's content (tests).
  - AC2-5 Content renderer passes XSS corpus; CSP enforced.
  - AC2-6 Image upload validated (type, size, re-encode).
- **Dependencies:** Phase 1. Content team availability (OD-12). Hierarchy Subject → Course → Module → Topic → Lesson (OD-24 ✅); MVP subjects limited to those verified in the official spec via OD-01 (OD-25 ✅).
- **Tests:** workflow state-machine tests, renderer tests, authz matrix, E2E journey 3.
- **Security:** T4, T8 (images), T22.
- **Out of scope:** video, question bank, roadmap. **Rollback:** flags `studio`, `media_library`; additive migrations.

## Phase 3 — Learning engine, diagnostics, adaptive roadmap
- **Scope:** F-18–F-24, F-33. Prerequisite DAG, versioned roadmaps with migration mapping, diagnostic sessions,
  mastery model, recommendation engine, adventure map UI, spaced revision, progress history.
- **Acceptance criteria:**
  - AC3-1 Cycles rejected with path; DAG validation tested.
  - AC3-2 Publishing roadmap v2 preserves existing mastery/completion via mapping (test).
  - AC3-3 Recommendations deterministic for given state; reasons returned.
  - AC3-4 Video-less topics fully completable (FR-047 test).
  - AC3-5 Adventure map meets performance budget on low-end profile and has list fallback.
  - AC3-6 Production mascot and world illustrations are original, listed in `design/ASSET_PROVENANCE.md` with a
    similarity review; reference mockups are not shipped as assets.
- **Dependencies:** Phase 2 content; question types from Phase 4 for diagnostics (diagnostic may use QUIZ lessons first).
- **Tests:** algorithm unit tests with fixtures, E2E journey 2. **Security:** object policies on progress data.
- **Out of scope:** exams, rewards. **Rollback:** `spaced_revision` flag; roadmap versions immutable.

## Phase 4 — Assessment, mock examinations, mistake tracking
- **Scope:** F-25–F-32 (excluding P2 F-27). Question bank with 6 core types (+ image P1), bulk import, exam
  template builder per academic year with source verification, attempts with snapshots and server timing, grading,
  result analysis, mistake notebook.
- **Acceptance criteria:**
  - AC4-1 No exam rule in code (code review + grep test for template constants).
  - AC4-2 First real `ExamTemplate` entered only after OD-01 verification; otherwise labelled UNVERIFIED.
  - AC4-3 Answer keys never serialized to student endpoints (schema test).
  - AC4-4 Deadline enforced server-side; resume after disconnect works.
  - AC4-5 Bulk import: invalid rows reported, preview before commit, atomic commit.
  - AC4-6 Snapshot immutable; regrading creates a new grading record with audit.
- **Dependencies:** Phase 3; OD-01/OD-02. **Tests:** journey 4, timing tests, import tests.
- **Security:** T1, T14 (keys), T17 (import size). **Rollback:** `mock_exams`, `bulk_import` flags.

## Phase 5 — Gamification, missions, rankings, leagues
- **Scope:** F-34–F-39, F-41, F-42. XP/U-Coin ledgers, achievements, missions, avatar shop, U-Rating, leagues,
  leaderboards, nickname moderation, game framework + 4 templates.
- **Acceptance criteria:**
  - AC5-1 Concurrency tests: exactly-once ledger entries.
  - AC5-2 Rating changes only from rated attempts; provisional players hidden.
  - AC5-3 Leaderboards expose only pseudonym/avatar/league/rating; hidden children excluded; small-district protection.
  - AC5-4 No purchasable XP/U-Coin/rating anywhere (code + schema review).
  - AC5-6 No streak mechanics, urgency counters or promotional countdowns; no subscription offers in the child app;
    timers only in exams and competitive rounds.
  - AC5-5 Games configured from Studio data against template schemas.
- **Dependencies:** Phase 4. OD-11 (league thresholds). **Security:** T12, T14, T15.
- **Rollback:** flags per feature; ledgers corrected by compensating entries.

## Phase 6 — AI Ustozjon, knowledge base, speech adapters, avatar
- **Scope:** F-44–F-46, F-49, F-50. Provider interfaces + mocks, RAG over published content (pgvector), safety
  pipeline, quotas/cost caps, math verifier, TTS adapter, avatar animation; provider bake-off **only with approved budget**.
- **Acceptance criteria:**
  - AC6-1 Works end-to-end with mock providers (clearly labelled) in dev and CI.
  - AC6-2 Red-team suite (uz/ru) meets agreed thresholds; AI identifies as AI in first message.
  - AC6-3 Quotas and global budget cap enforced (tests); kill switch flag works.
  - AC6-4 No provider key reachable from frontend (bundle scan); keys only in server secrets.
  - AC6-5 Real provider enabled only after owner approval recorded in BUDGET.md and legal review of terms.
- **Dependencies:** Phase 2 content, OD-06 (AI budget), OD-13, legal review. **Security:** T11, T12, T17, T18.
- **Rollback:** `ai_tutor`/`ai_voice` flags; provider switch via config.

## Phase 7 — Video infrastructure
- **Scope:** F-52. Upload pipeline, scanning, FFmpeg HLS, subtitles, signed playback, progress.
- **Acceptance criteria:** AC7-1 malicious/oversized uploads rejected; AC7-2 transcoding sandboxed and idempotent;
  AC7-3 playback URLs expire and require entitlement; AC7-4 missing/failed video never blocks topic completion.
- **Dependencies:** storage decision (OD-07, budget). **Security:** T8, T17. **Rollback:** `video` flag.

## Phase 8 — Parent portal and billing architecture
- **Scope:** F-54–F-59, F-66, F-11 UI. Parent dashboards, controls, consent/data-request UI, weekly summaries,
  plans/entitlements/subscriptions, Click/Payme adapters (sandbox only unless approved), notifications.
- **Acceptance criteria:** AC8-1 parents see only linked children (matrix); AC8-2 controls enforced server-side;
  AC8-3 webhook signature/replay/amount tests; AC8-4 no simulated success outside tests; AC8-5 export/deletion works end-to-end.
- **Dependencies:** OD-10 pricing, merchant agreements, legal review. **Security:** T13, T16, T19.
- **Rollback:** `billing`, `payments_live` flags.

## Phase 9 — Beta testing, security, performance, accessibility
- **Scope:** closed beta with consenting families (consent + legal review complete), F-63 support console,
  penetration test (internal + optional external — cost needs approval), load test, accessibility audit, backup/restore drill.
- **Acceptance criteria:** AC9-1 load test report vs NFR-01/02 with real measurements; AC9-2 no open critical/high
  security findings; AC9-3 WCAG 2.2 AA checks on key flows; AC9-4 restore drill meets RPO/RTO; AC9-5 beta feedback triaged.
- **Rollback:** beta cohort flags; data from beta handled per retention policy.

## Phase 10 — Production launch
- **Scope:** production infrastructure (approved budget), monitoring, incident runbooks, legal documents published,
  database registration and any regulatory steps completed per lawyer.
- **Acceptance criteria:** AC10-1 all P0 + P1 features accepted or explicitly deferred by owner; AC10-2 go-live checklist signed;
  AC10-3 rollback plan tested. **Rollback:** blue/green or maintenance-mode fallback.

## Phase 11 — Arena and expanded mini-games
- **Scope:** F-27, F-40, F-43, F-47, F-51, F-60, F-62, F-64. Django Channels, matchmaking, server-authoritative timing.
- **Acceptance criteria:** reconnect within window, immutable match records, idempotent rating update, AI opponent labelled.
- **Rollback:** `arena` flag.

## Phase 12 — Native mobile apps and live classes
- **Scope:** F-65 Flutter apps (token auth), F-53 live classes after provider/legal/budget approval; F-48, F-61 as approved.
- **Acceptance criteria:** defined at phase start. **Rollback:** app store staged rollout; `live_classes` flag.

---

## Upgrade and maintenance items (cross-phase)
- Django 5.2 LTS → next LTS migration (target after 6.2 LTS is released and ecosystem supports it).
- Quarterly dependency and threat-model review.
