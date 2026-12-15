# Risk Register

Scale: Likelihood (L) and Impact (I) 1–5; Score = L×I. Reviewed at every phase end.

| ID | Risk | L | I | Score | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|---|
| R-01 | Exam format changes or is misread → mock exams mislead families | 3 | 5 | 15 | Templates as data; source + verification status; UNVERIFIED label; yearly review (OD-01) | Head teacher | Open |
| R-02 | Child personal data breach | 2 | 5 | 10 | Minimization, authz matrix, encryption, audits, pen test | Tech lead | Open |
| R-03 | Non-compliance with Uzbek personal-data rules (localization, registration, cross-border AI processing) | 3 | 5 | 15 | Legal review before any real data; hosting decision OD-07 | Owner | Open |
| R-04 | AI tutor gives wrong or unsafe answers to children | 3 | 5 | 15 | RAG on approved content, math verifier, safety filters, red-team suite, reporting, kill switch | AI lead | Open |
| R-05 | AI/speech costs exceed budget | 3 | 4 | 12 | Quotas, global cap auto-pause, caching, routing, cost dashboards | Owner | Open |
| R-06 | Uzbek-language AI/speech quality insufficient | 3 | 4 | 12 | Bake-off with native reviewers; text-first; teacher-approved explanations | AI lead | Open |
| R-07 | Content production bottleneck (bilingual, reviewed) | 4 | 4 | 16 | Studio workflow efficiency, import tools, clear content plan (OD-12) | Owner | Open |
| R-08 | Ranking manipulation / cheating damages trust | 3 | 3 | 9 | Rated-only rating, server timing, item exposure control, anomaly review | Tech lead | Open |
| R-09 | Gamification drives unhealthy use | 2 | 4 | 8 | No punitive streaks, time limits, parent controls, no night notifications | Product | Open |
| R-10 | Performance poor on low-end devices / weak networks | 3 | 4 | 12 | Budgets in CI, lite mode, SSR, lazy assets | Frontend lead | Open |
| R-11 | Scope creep from large vision | 4 | 3 | 12 | Phased roadmap, P0–P3, approval gates | Owner | Open |
| R-12 | Over-engineering slows delivery | 3 | 3 | 9 | Simplicity guardrails (ARCHITECTURE §9), ADRs with trade-offs | Tech lead | Open |
| R-13 | Dependency incompatibility (newest versions) | 2 | 3 | 6 | Version policy ADR-0009, spike, pinning | Tech lead | Open |
| R-14 | Public repository leaks secrets or sensitive plans | 3 | 4 | 12 | gitleaks, .gitignore, review before push; owner to make private (OD-19) | Owner | Open |
| R-15 | Brand/legal risk from implying official affiliation ("Presidential Schools") | 2 | 4 | 8 | Copy review, disclaimers, legal review of naming | Owner | Open |
| R-16 | Payment fraud / webhook forgery | 2 | 4 | 8 | Signature verification, idempotency, reconciliation | Tech lead | Open |
| R-17 | Copyright infringement in question content | 3 | 4 | 12 | Original content policy, source/licence fields, takedown process | Head teacher | Open |
| R-18 | Single-person dependency (owner as only reviewer/approver) | 3 | 3 | 9 | Document decisions; define backup approver | Owner | Open |
| R-19 | Hosting provider in Uzbekistan lacks managed services → ops burden | 3 | 3 | 9 | Docker Compose simplicity, backup automation, runbooks | DevOps | Open |
| R-20 | Mock implementations mistaken for real features | 2 | 4 | 8 | `Mock*` naming, `[MOCK]` labels, production startup guard | Tech lead | Open |
| R-21 | AI-generated reference art may resemble third-party works; copyright in AI output may be limited | 2 | 4 | 8 | Provenance recorded (ASSET_PROVENANCE.md); references only; original production mascot with similarity review; PNGs kept out of public repo | Owner | Open (reduced 2026-12-12) |
| R-22 | UI and error-message translations (uz, ru) were drafted by an AI assistant and may contain unnatural or wrong wording | 3 | 2 | 6 | Native-speaker review of `frontend/i18n`, `studio/i18n` and `backend/locale` before any pilot; key-parity tests prevent missing strings | Owner | Open (2026-12-12) |
| R-23 | In local dev the student app (:3000) and Studio (:3001) share the API session cookie because browsers scope cookies by host, not port | 2 | 2 | 4 | Use separate browser profiles in dev; staging/production give Studio its own host and cookie name (ADR-0006, DEPLOYMENT) | Tech lead | Open (2026-12-12) |
| R-24 | MinIO community images retired upstream; media storage choice pending | 2 | 2 | 4 | Phase 2: private local filesystem adapter behind Django storages; SeaweedFS recommended for S3 (OD-29) | Tech lead | Mitigated (2026-12-15), OD-29 awaiting confirmation |
| R-25 | District reference data (209 districts) is compiled from public lists and an unlicensed PyPI dataset, not yet checked against the official SOATO classifier | 3 | 2 | 6 | Marked `UNVERIFIED` in `geo/data/districts.json`; only used for the optional child district; verify against stat.uz SOATO before beta | Head teacher / tech lead | Open (2026-12-12) |
| R-26 | Real SMS/e-mail delivery and password reset are missing (web CSP and export encryption closed in Phase 2); the platform cannot go to production as is | 3 | 4 | 12 | Listed as production blockers in `docs/security/AUTH_SECURITY_REVIEW_PHASE_1.md` §4; budget approval needed for providers | Owner / tech lead | Open (2026-12-12) |
| R-27 | Parents who lose access to every linked sign-in method can only be recovered manually by support; no self-service recovery codes yet | 2 | 3 | 6 | Encourage linking two methods; support-assisted recovery procedure in SECURITY.md §8; recovery codes as a follow-up | Tech lead | Open (2026-12-12) |
| R-28 | Telegram sign-in is tested only against the mock provider; real bot behaviour (deep links, webhooks, rate limits, blocks in Uzbekistan) is unverified | 3 | 3 | 9 | Owner creates a free bot; token only in server env; manual end-to-end test before closed beta; e-mail code as fallback | Owner + tech lead | Open (2026-12-12) |
| R-29 | Only TEXT lessons are implemented; QUIZ (Phase 4), INTERACTIVE (Phase 5), VIDEO/AUDIO/DOCUMENT (Phase 7), AI (Phase 6) and LIVE (Phase 12) are placeholders, so early content is text-only | 2 | 3 | 6 | Lesson type registry; placeholders never block learning and are hidden from students; ROADMAP Phase 2 listed QUIZ/INTERACTIVE — deferred to their engine phases | Tech lead | Open (2026-12-15) |
| R-30 | Studio and student UI strings and the sample E2E texts are AI-drafted; Uzbek/Russian wording needs native review (extends R-22) | 2 | 3 | 6 | Head teacher reviews the catalogs before beta | Head teacher | Open (2026-12-15) |
| R-31 | A head teacher cannot publish alone: approval needs a second staff member with review permission (reviewer ≠ author) | 2 | 3 | 6 | Invite a content editor/teacher reviewer before content production; owner may later decide an explicit single-reviewer exception | Owner | Open (2026-12-15) |
| R-32 | Topic prerequisites are stored and cycle-checked but not yet enforced for students (learning engine is Phase 3) | 1 | 3 | 3 | Phase 3 roadmap/DAG work | Tech lead | Open (2026-12-15) |
