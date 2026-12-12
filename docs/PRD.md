# Ustozjon — Product Requirements Document (PRD)

| Field | Value |
|---|---|
| Status | Draft for owner review (Phase 0) |
| Version | 0.1.0 |
| Owner | Project owner (approval required) |
| Last updated | 2026-12-11 |

> **Labels used in every Ustozjon document**
> - **[CONFIRMED]** — stated by the project owner in the master prompt or later written approval.
> - **[PROPOSED]** — a recommendation from the Phase 0 team. Safe and reversible default; needs owner approval.
> - **[OPEN]** — unresolved; tracked in [`governance/OPEN_DECISIONS.md`](governance/OPEN_DECISIONS.md).
> - **[UNVERIFIED]** — a fact found in a secondary source that must be checked against an official source before use.

---

## 1. Product vision [CONFIRMED]

Ustozjon is an independent, nationwide, bilingual (Uzbek Latin default, Russian) educational platform for children
preparing for admission to Presidential Schools in Uzbekistan. It combines structured courses, an adaptive learning
roadmap, a talking AI teacher, mock exams, gamification, fair knowledge rankings, parent dashboards and teacher content
management. It must feel like an **educational adventure**, not a school management system.

### 1.1 Positioning constraints [CONFIRMED]
- Ustozjon is **not** affiliated with the government, the Agency of Presidential Educational Institutions, or any school.
  No UI copy, logo, domain or marketing may imply official status.
- Ustozjon never promises or implies guaranteed admission. Internal readiness metrics are **not** admission probabilities.

### 1.2 Problem statement [PROPOSED]
Families preparing a Grade 4 child for a competitive entrance exam rely on private tutors (costly, uneven quality,
concentrated in big cities) and unstructured question collections. Children in regions have less access to
quality preparation. Ustozjon provides structured, adaptive, affordable preparation in the child's own language,
with transparent progress for parents.

## 2. Target users

| Persona | Description | Primary goals |
|---|---|---|
| **Student** (9–11 y.o.) [CONFIRMED] | Completing Grade 4 / entering Grade 5. Often on a shared or low-end Android phone, sometimes on weak mobile data. Reads Uzbek Latin or Russian. | Learn in a fun way, see progress, practise exam-style tasks, earn rewards. |
| **Parent / guardian** [CONFIRMED] | Creates the account, gives consent, pays (later). May have several children. | Understand progress honestly, control screen time and AI use, manage subscription. |
| **Teacher** [CONFIRMED] | Creates and maintains lessons, questions, tests, game content. | Author content without developers, see learner difficulties in their content. |
| **Head teacher** [CONFIRMED] | Owns curriculum quality. | Review/approve content, manage teachers, configure exam templates and roadmaps. |
| **Content editor** [CONFIRMED] | Translator / proofreader. | Translate and approve uz/ru versions. |
| **Moderator** [CONFIRMED] | Child-safety moderation. | Review nicknames/avatars, AI safety flags, reports. |
| **Support** [CONFIRMED] | Customer support. | Help parents with accounts without seeing more than needed. |
| **Super admin** [CONFIRMED] | Platform operator. | Feature flags, roles, configuration, audit. |

## 3. Scope overview

### 3.1 Confirmed non-negotiable requirements [CONFIRMED]
The 18 non-negotiable requirements from the master prompt (§2) are recorded verbatim as `NFR-NN-01..18` in
[`governance/TRACEABILITY.md`](governance/TRACEABILITY.md) and are binding for every phase. Key ones:
Uzbek Latin default; all UI strings localized; independent content translations with approval states;
teacher-managed content without code changes; platform usable without videos; server-enforced feature flags;
no hardcoded annual exam rules; no unmoderated private messaging, targeted ads, gambling or manipulative monetization;
privacy/security by design; no secrets in frontend; no spending without approval; no real student data in dev/test;
no unverified compliance claims; no fake implementations or fake test results.

### 3.1a Design decisions (owner, 2026-12-12) [CONFIRMED]
Accepted child-safety, privacy and accessibility corrections from the design package review; no imagery implying
government affiliation; text language selectors `O‘zbekcha` / `Русский`; subscriptions and payments only in the parent
portal; competitive rankings by U-Rating, not XP; safe pseudonyms; no manipulative streaks, artificial urgency or
promotional countdowns; colorful, playful, animated, adventure-based student experience; professional Studio and
Parent Portal. Details: [design/DESIGN_PACKAGE_REVIEW.md](design/DESIGN_PACKAGE_REVIEW.md), [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) §0.

### 3.2 Out of scope for the whole MVP [PROPOSED]
- Direct chat between users (child↔child, child↔teacher). Only moderated, structured interactions.
- Public user-generated content (forums, comments).
- Advertising of any kind.
- Native mobile apps (Phase 12; responsive web/PWA first).
- Live classes (architecture only; disabled by flag).
- Biometric anti-cheat, webcam proctoring.
- A separate "Kutubxona" (Library) section; published lessons open through the learning roadmap. Scope revisited at P2. [CONFIRMED, OD-28]

## 4. Functional requirements

Requirement IDs (`FR-xxx`) map to features (`F-xx`) in [`governance/FEATURE_INVENTORY.md`](governance/FEATURE_INVENTORY.md)
and to phases in [`ROADMAP.md`](ROADMAP.md). Priority scale:

| Priority | Meaning |
|---|---|
| **P0** | Required for the MVP closed beta (end of Phase 9). The product is not viable without it. |
| **P1** | Required for public production launch (Phase 10). |
| **P2** | Planned post-launch improvement. |
| **P3** | Future / exploratory; architecture must not block it. |

### 4.1 Identity, consent and geography
- **FR-001 (P0)** A parent signs up and signs in without a password via Telegram (one-click confirm in the bot, or a 6-digit code from the bot) or an e-mail code; each method is behind its own flag. SMS sign-up (phone + OTP + password) is kept behind the disabled `auth_sms` flag; Google sign-in is reserved (`auth_google`, off). A parent can link several methods; accounts are never linked automatically. [APPROVED 2026-12-12, OD-04 revision, ADR-0012]
- **FR-002 (P0)** A parent creates one or more child profiles. Children do not self-register. [PROPOSED]
- **FR-003 (P0)** Child login uses a parent-issued method suitable for a 9–11 year old (username + PIN/picture password or parent-device handoff). [OPEN OD-05]
- **FR-004 (P0)** Parental consent is captured before any child data processing, is versioned, and can be withdrawn. Withdrawal triggers the deletion workflow.
- **FR-005 (P0)** Parent↔child links can only be created by the parent who created the child, or by a verified invitation flow for a second guardian. Support staff cannot create links silently.
- **FR-006 (P0)** Staff accounts (all roles except PARENT/STUDENT) require MFA (TOTP) and are created only by SUPER_ADMIN/HEAD_TEACHER invitation.
- **FR-007 (P0)** Regions and districts are configurable data (seeded from an official list), never hardcoded.
- **FR-008 (P0)** Session management: list and revoke sessions; short-lived access tokens; rotation of refresh tokens.
- **FR-009 (P0)** Account lifecycle: deactivate, export (parent), delete (parent), with retention rules from [`CHILD_SAFETY.md`](CHILD_SAFETY.md).
- **FR-010 (P0)** Account recovery for parents via verified channel; children recover only through the parent.

### 4.2 Course CMS and Ustozjon Studio (teacher dashboard)
- **FR-020 (P0)** Hierarchy: Subject → Course → Module → Topic → Lesson (uz: Fan → Kurs → Modul → Mavzu → Dars). All configurable via Studio. [CONFIRMED, OD-24]
- **FR-021 (P0)** Lesson types: `TEXT`, `QUIZ`, `INTERACTIVE` available at MVP. `VIDEO`, `AI_SESSION` (P1), `AUDIO`, `DOCUMENT` (P2), `LIVE` (P3, disabled). The type list is an extensible registry, not an enum hardcoded in the frontend.
- **FR-022 (P0)** Publication workflow: `DRAFT → IN_REVIEW → APPROVED → PUBLISHED → ARCHIVED`, with "changes requested" back to `DRAFT`. Published content is immutable; edits create a new version.
- **FR-023 (P0)** Every content item has independent `uz` and `ru` translations, each with its own approval state. A locale version is visible to students only when that translation is `PUBLISHED`.
- **FR-024 (P0)** Version history with diff view and restore-as-new-draft.
- **FR-025 (P0)** Math rendering with KaTeX in lessons, questions and explanations.
- **FR-026 (P0)** Studio is a separate, professional UI with role-based navigation.
- **FR-028 (P0)** Subjects are configurable data. The MVP includes only the subjects listed in the official exam
  specification of the relevant academic year, verified through OD-01; additional subjects may be added later as
  general educational content and are never labelled as exam subjects unless the specification includes them. [CONFIRMED, OD-25]
- **FR-027 (P1)** Media library (images, later audio/video) with authenticated upload and malware/type checks.

### 4.3 Roadmap engine and learning
- **FR-040 (P0)** Topics form a prerequisite graph. Saving a cycle is rejected server-side.
- **FR-041 (P0)** Roadmaps are versioned. Publishing a new roadmap version never deletes or resets existing student progress; progress is attached to stable topic/competency IDs and migrated by explicit mapping.
- **FR-042 (P0)** Diagnostic assessment at onboarding (and optionally later) seeds the student's mastery estimates.
- **FR-043 (P0)** Personalized path: the next recommended activities are computed from mastery, prerequisites and the exam template.
- **FR-044 (P0)** Mastery tracking per competency (see algorithm in [`TECHNICAL_SPEC.md`](TECHNICAL_SPEC.md) §6).
- **FR-045 (P1)** Spaced revision schedule for mastered competencies.
- **FR-046 (P0)** Adventure map UI: the roadmap is shown as a journey through illustrated "worlds".
- **FR-047 (P0)** Unavailable lesson types (e.g. video not yet recorded) are hidden or replaced by approved alternatives; they never block progression.

### 4.4 Assessment and exams
- **FR-060 (P0)** Question types at MVP: single choice, multiple choice, numeric, short text (normalized exact/accepted variants), matching, ordering. Image-based (P1), audio (P2), interactive (P2).
- **FR-061 (P0)** Questions are versioned with bilingual translations, explanations, difficulty, competency tags and an approved answer key.
- **FR-062 (P1)** Bulk import (CSV/XLSX/JSON) with schema validation, preview, dry run and per-row error report before commit.
- **FR-063 (P0)** Exam templates are configured per academic year: sections, subjects, question counts, difficulty mix, time limits, scoring rules, stage structure. **No exam rule is hardcoded.**
- **FR-064 (P0)** Each exam template records its official source reference and a verification status (`UNVERIFIED`, `VERIFIED_BY_HEAD_TEACHER`). Unverified templates cannot be labelled as "official format" in the UI.
- **FR-065 (P0)** Exam attempts: server-controlled start/deadline, immutable snapshot of questions and answer keys at start, autosave, resume after disconnect within the deadline.
- **FR-066 (P0)** Configurable grading (per-question points, partial credit rules, negative marking on/off).
- **FR-067 (P0)** Result analysis: per-section and per-competency breakdown, time per question, mistakes added to the mistake notebook.
- **FR-068 (P0)** Mistake notebook with targeted re-practice.

### 4.5 Learning analytics
- **FR-080 (P0)** Progress history for student and parent.
- **FR-081 (P0)** "Readiness" indicators are described as practice performance against the configured template, with explicit disclaimer. Never "chance of admission".
- **FR-082 (P1)** Weekly parent summary (in-app; e-mail/SMS/Telegram later behind a flag and approval).
- **FR-083 (P2)** Teacher analytics on item difficulty and common mistakes (aggregated, no unrelated student identity).

### 4.6 Gamification
- **FR-100 (P0)** XP ledger: append-only, idempotent reward events, XP only for learning progress.
- **FR-101 (P1)** U-Coin ledger: non-monetary, earned only, spent only on cosmetics. Cannot be bought, transferred or cashed out.
- **FR-102 (P1)** Achievements, daily missions and educational quests configurable in Studio.
- **FR-103 (P1)** Avatar customization with moderated, pre-approved assets only.
- **FR-104 (P0)** No loot boxes, random paid rewards, paid boosts, streak mechanics, artificial urgency, promotional
  countdowns or pressure notifications. Countdown timers only for exams and competitive events. [CONFIRMED 2026-12-12]
- **FR-105 (P0)** Subscription offers and payment controls appear only in the parent portal, never in the child app. [CONFIRMED 2026-12-12]
Full rules: [`GAMIFICATION.md`](GAMIFICATION.md).

### 4.7 Rankings and leagues
- **FR-120 (P1)** U-Rating computed only from comparable assessments (rated quizzes/mock exams/Arena), not from activity time or spending.
- **FR-121 (P1)** Leaderboards: national, regional, district, subject, seasonal. Friend and group boards (P2) require parent-approved connections.
- **FR-122 (P1)** Leagues Bronze, Silver, Gold, Platinum, Diamond, Elite with thresholds configured in Studio.
- **FR-123 (P0 for any ranking)** Only pseudonymous child-safe display names and approved avatars; no real names, schools, photos or exact location below district.
- **FR-124 (P1)** Anti-cheat controls and documented fairness rules.

### 4.8 Arena (P2/P3)
- **FR-140 (P2)** 1v1 and friend matches, AI practice opponent clearly labelled "AI".
- **FR-141 (P3)** Team matches and nationwide tournaments.
- **FR-142 (P2)** Server-authoritative timing, reconnect, immutable match record, idempotent rating update.

### 4.9 Educational games
- **FR-160 (P1)** A game framework where each game is a **template** (code) plus **content/config** (Studio data). Initial templates: mental arithmetic, number patterns, memory, balance scale equations.
- **FR-161 (P2)** Geometry lab, fraction lab, logic puzzles, English vocabulary, quests, module completion challenges.

### 4.10 AI Ustozjon
- **FR-180 (P1)** Text chat tutor in uz/ru grounded in **approved, published** content (RAG). Always identifies itself as AI.
- **FR-181 (P1)** Math answer verification by a deterministic checker (e.g. SymPy) — the LLM explains, it does not grade.
- **FR-182 (P1)** Text-to-speech output; animated avatar with simple mouth movement.
- **FR-183 (P2)** Speech-to-text input (opt-in by parent), lip-sync, structured whiteboard actions.
- **FR-184 (P3)** Image-based question understanding.
- **FR-185 (P1)** Parental controls: AI on/off, daily message/minute quota. Platform-wide cost caps.
- **FR-186 (P1)** Safety: topic restriction, input/output filters, prompt-injection defences, escalation to moderator.
- **FR-187 (P2)** AI-assisted content drafting in Studio; output is always `DRAFT` and requires human approval.
Full policy: [`AI_POLICY.md`](AI_POLICY.md).

### 4.11 Media, video and live classes
- **FR-200 (P1)** Authenticated upload, object storage, async FFmpeg → HLS transcoding, subtitles (uz/ru), signed playback URLs, playback progress.
- **FR-201 (P0)** Missing video never blocks learning (see FR-047).
- **FR-202 (P3)** Live classroom: scheduling, attendance, moderated interaction, provider adapter, recordings. Disabled by feature flag until approved.
Architecture: [`MEDIA_AND_LIVE.md`](MEDIA_AND_LIVE.md).

### 4.12 Parent portal
- **FR-220 (P0)** Multiple child profiles, progress, exam results, pseudonymous ranking position.
- **FR-221 (P0)** Parental controls: daily time limit, AI access, ranking visibility (child can be hidden from public boards).
- **FR-222 (P0)** Consent management and data export/deletion requests.
- **FR-223 (P1)** Subscription management.

### 4.13 Billing
- **FR-240 (P1)** Plans, entitlements, usage quotas and subscriptions configured as data.
- **FR-241 (P1)** Payment provider interface with Click and Payme adapters; real integration requires owner approval and merchant contracts. No simulated success in any non-test environment.
- **FR-242 (P1)** Signed/verified webhooks, idempotency keys, immutable payment event log.
- **FR-243 (P1)** Pricing is **not defined** in Phase 0. [OPEN OD-10]

### 4.14 Platform configuration
- **FR-260 (P0)** Server-enforced feature flags (global, per role, per percentage, per user allowlist). Frontend reads flags from the API only for display.
- **FR-261 (P0)** Audit events for every staff action and every security-relevant event.
- **FR-262 (P0)** Application settings (limits, quotas, thresholds) editable by SUPER_ADMIN with audit.

## 5. Non-functional requirements (summary)

| ID | Requirement | Type |
|---|---|---|
| NFR-01 | Up to 100,000 registered users planned; first load test target 1,000 concurrent active users. | Target, not proven [CONFIRMED] |
| NFR-02 | P95 < 500 ms for ordinary API endpoints under defined test conditions (see TEST_STRATEGY §7). | Target [CONFIRMED] |
| NFR-03 | 99.9% availability objective (≈43 min downtime/month). | Objective [CONFIRMED] |
| NFR-04 | Usable on low-end Android (2 GB RAM class) and 3G-class connections; initial student JS bundle budget ≤ 250 KB gzip [PROPOSED]. | Target |
| NFR-05 | WCAG 2.2 AA for text contrast and keyboard/focus; `prefers-reduced-motion` honoured. | [PROPOSED] |
| NFR-06 | All UI strings localized uz/ru; Uzbek Latin default. | [CONFIRMED] |
| NFR-07 | Privacy-by-design, data minimization, configurable retention. | [CONFIRMED] |

Details in [`TECHNICAL_SPEC.md`](TECHNICAL_SPEC.md).

## 6. Exam specification handling [CONFIRMED rule, UNVERIFIED data]

Exam rules change yearly and are published by the responsible agency. Phase 0 research found:
- The agency's site published admission exam specifications for the **2026/2027 academic year** on 2026-05-04, with
  separate documents for Presidential Schools covering **English, Mathematics and Thinking Skills**
  ([gov.uz announcement](https://gov.uz/oz/ima/news/view/159907), [talimxabarlari.uz summary](https://talimxabarlari.uz/71389/)).
- A secondary news source describes a two-stage format (stage 1 mathematics; stage 2 mathematics/critical thinking and
  English) with specific question counts ([anhor.uz](https://anhor.uz/uzl/news/ixtisoslashtirilgan-maktablarga-hujjat-topshirish/)). **The year of that article and its numbers are [UNVERIFIED].**

Therefore: Ustozjon stores exam formats only as data (`ExamTemplate` per academic year) entered by a HEAD_TEACHER
from the official PDF, with the source URL attached. Phase 0 does **not** encode any question count, time limit
or scoring rule. See [`governance/EXAM_SOURCES.md`](governance/EXAM_SOURCES.md).

## 7. Success metrics [PROPOSED]
- Weekly active learners / registered learners.
- Median learning minutes per active learner per week (healthy range, not "maximize").
- Mastery gain per competency between diagnostic and mock exams.
- Parent-reported usefulness (in-app survey).
- Content pipeline: approved bilingual lessons per week.
- Safety: zero exposure of child PII in public surfaces; moderation queue SLA.
We deliberately **do not** optimize for raw screen time.

## 8. Assumptions [PROPOSED]
1. Primary devices are Android phones and shared family laptops; iOS is secondary.
2. Children do not own an e-mail or phone; parents control the account.
3. Initial content is created by a small team of teachers already engaged by the owner. [OPEN OD-12]
4. Uzbek Cyrillic is not required at launch (architecture allows adding a locale). [OPEN OD-03]
5. English subject content is taught with uz/ru instructions; English text itself is not translated.

## 9. Related documents
[TECHNICAL_SPEC](TECHNICAL_SPEC.md) · [ARCHITECTURE](ARCHITECTURE.md) · [DATABASE](DATABASE.md) · [API_SPEC](API_SPEC.md) ·
[CONTENT_LOCALIZATION](CONTENT_LOCALIZATION.md) · [DESIGN_SYSTEM](DESIGN_SYSTEM.md) · [GAMIFICATION](GAMIFICATION.md) ·
[AI_POLICY](AI_POLICY.md) · [MEDIA_AND_LIVE](MEDIA_AND_LIVE.md) · [SECURITY](SECURITY.md) · [CHILD_SAFETY](CHILD_SAFETY.md) ·
[CONTENT_POLICY](CONTENT_POLICY.md) · [TEST_STRATEGY](TEST_STRATEGY.md) · [ROADMAP](ROADMAP.md) · [DEPLOYMENT](DEPLOYMENT.md) ·
[BUDGET](../BUDGET.md)
