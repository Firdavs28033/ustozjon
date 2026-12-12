# Open Decisions Register

Each decision has a **safe, reversible default** used for planning until the owner decides. "Needed by" = the phase
that is blocked without a decision.

| ID | Decision | Proposed default | Why | Needed by | Owner approval? |
|---|---|---|---|---|---|
| OD-01 | Official Presidential School exam format for the target academic year | Enter as `ExamTemplate` only after HEAD_TEACHER/owner verifies the official PDF; until then sample template labelled UNVERIFIED | Non-negotiable 11; sources in EXAM_SOURCES.md | Phase 4 | Yes |
| OD-02 | Which academic year(s) to support first (2026/2027 spec published; 2027/2028 unknown) | Build template per year; start with latest official | Rules change yearly | Phase 4 | Yes |
| OD-03 | Add Uzbek Cyrillic locale? | Not at launch; architecture supports it | Scope control | Phase 10 | Yes |
| OD-03b | Content fallback when a lesson lacks the child's locale | **Resolved by design package v1:** label available language + explicit choice; never silent | Owner input | Phase 2 | Done (confirm in review) |
| OD-04 | Parent primary sign-up method | Approved 2026-12-12: phone + OTP (mock SMS sink), e-mail optional. **Revised and approved by the owner later on 2026-12-12 (Authentication Architecture Revision):** passwordless parent sign-in via Telegram one-click, Telegram code and e-mail code, each behind a flag; SMS sign-up kept behind the disabled `auth_sms` flag; Google reserved (`auth_google`, off). Telegram proves no phone, age or parental status. Implemented in PR #2 (Phase 1); real Telegram not yet tested with a real bot (R-28). Children (OD-05) and staff TOTP unchanged | ADR-0012 | — | **Approved (revised)** |
| OD-05 | Child login method | **Approved by owner 2026-12-12:** parent-created username + 6-digit PIN, plus "log in from parent's device" handoff | Implemented in Phase 1 (`identity`) | Phase 1 | **Approved** |
| OD-06 | AI monthly budget and per-child quotas | AI disabled until budget set; default quota proposal 30 msgs/day | Cost control | Phase 6 | Yes (spending) |
| OD-07 | Production hosting location/provider | Decide after legal review. **Phase 1 uses a local development environment only** (Docker Compose on developer machines, no cloud resources) | Personal data localization rules (SECURITY §6) | Later phase (staging Phase 9, production Phase 10) | Yes (spending + legal) |
| OD-08 | Font family | **Approved by owner 2026-12-12:** self-hosted Nunito (SIL OFL 1.1, `@fontsource/nunito`); U+02BB, U+2018/U+2019 and Cyrillic coverage verified with fontTools on 2026-12-12 | Uzbek glyph support, privacy | Phase 1 | **Approved** |
| OD-09 | Mascot animation technology and mascot design | **Approved by owner 2026-12-12:** MVP — original SVG mascot illustrations with lightweight CSS animations; later — lazy-loaded Lottie Light; Rive deferred until a justified requirement and explicit budget approval; Three.js deferred to future advanced 3D. A renderer-independent `UstozjonMascot` component with semantic states (idle, greeting, thinking, speaking, listening, teaching, celebrating, encouraging, resting), static fallback, reduced motion, original artwork with provenance, consistent identity, low-end Android, future TTS/lip-sync hooks, no manipulative mechanics, no paid assets — built when a phase's approved scope needs it | `docs/research/MASCOT_TECHNOLOGY_EVALUATION.md` §7 | — | **Approved** |
| OD-10 | Pricing, free tier and plans | Not defined; billing built as configuration with no prices | Do not invent pricing | Phase 8 | Yes |
| OD-11 | League thresholds | Percentile bands recomputed nightly | Robust as population grows | Phase 5 | Yes |
| OD-12 | Content team (who authors/translates/reviews, how many) | Owner to confirm | Drives Phase 2 timeline | Phase 2 | Yes |
| OD-13 | What parents see of AI conversations | Summaries + flagged items, not full transcripts by default | Balance child trust and parent oversight | Phase 6 | Yes |
| OD-14 | Safeguarding escalation protocol (disclosure of harm) | Supportive response + moderator flag; no automatic external reporting until legal/child-protection advice | Legal and ethical complexity | Phase 6 | Yes + legal |
| OD-15 | Redis vs Valkey for production | Valkey or Redis per licence review; dev uses either | Licence terms differ | Phase 10 | Light |
| OD-16 | Error tracking/monitoring tooling | **Approved by owner 2026-12-12:** self-hosted or free tier only, no spend. Phase 1 ships structured JSON logs with request IDs and PII scrubbing; the concrete tool (e.g. self-hosted GlitchTip/Sentry) is chosen when a staging environment exists | Budget | Phase 1 (principle), Phase 9 (tool) | **Approved** |
| OD-17 | Bot protection for auth/OTP | **Approved by owner 2026-12-12:** per-IP/per-phone/per-account throttles, OTP attempt limits, PIN lockout; no third-party CAPTCHA that tracks children. Progressive challenges added if abuse is observed | Privacy | Phase 1 | **Approved** |
| OD-18 | Team size, timeline and phase durations | **Approved by owner 2026-12-12:** Firdavs — founder, CTO and system architect; his sister — head teacher, educational methodology and content owner; Claude Code — primary implementation assistant; ChatGPT — architecture, security and independent review assistant. Flexible targets (not strict deadlines): closed beta March 2027, nationwide launch April–May 2027 | ROADMAP §Timeline | — | **Approved** |
| OD-19 | Repository visibility (currently public by owner's choice) | Keep secrets out; owner plans to make it private later | Public repo exposes docs and future code | Any time | Owner |
| OD-20 | Geographic scope (Uzbekistan only?) | Uzbekistan only at launch | Avoid foreign child-privacy regimes initially | Phase 9 | Yes |
| OD-21 | Final UI palette | **Approved by owner 2026-12-12:** Design Package v1 is the main palette; `#5B36C9` primary action, `#857DA0` input/control border, `#514B68` placeholder text; earlier palette colors only as contrast-checked accents | DESIGN_SYSTEM §2 | — | **Approved** |
| OD-22 | Day streaks shown in mockups | **Resolved 2026-12-12:** no streak mechanics; optional neutral "days learned this week" | Owner decision | — | Done |
| OD-23 | "Premium" upsell in child screens | **Resolved 2026-12-12:** subscription offers and payment controls only in parent portal | Owner decision | — | Done |
| OD-24 | Content hierarchy order | **Approved by owner 2026-12-12:** Subject → Course → Module → Topic → Lesson (uz: Fan → Kurs → Modul → Mavzu → Dars) | PRD FR-020, DATABASE §4, UI_SCREENS 05 | — | **Approved** (closes C8) |
| OD-25 | MVP subjects | **Approved by owner 2026-12-12:** MVP includes only subjects in the official exam specification of the relevant academic year, verified through OD-01; subjects are configurable data; additional subjects may be added later as general educational content | PRD FR-028; OD-01 verification status unchanged | — | **Approved** (closes C9) |
| OD-26 | Mascot and illustration provenance/licence (mockup art) | **Resolved 2026-12-12:** OpenAI ChatGPT-generated references, recorded in `design/ASSET_PROVENANCE.md`; reference only; PNGs outside public repo | Owner statement | — | Done (residual risk R-21) |
| OD-27 | Flags, state symbols, "Prezident maktabi" building imagery | **Resolved 2026-12-12:** removed; text selectors `O‘zbekcha` / `Русский` | Owner decision | — | Done |
| OD-28 | "Kutubxona" (Library) | **Approved by owner 2026-12-12:** removed from MVP navigation; published lessons open through the learning roadmap; Library scope revisited at P2 | PRD §3.2, UI_SCREENS | P2 review | **Approved** (closes C13) |
| OD-29 | Object storage for media (S3-compatible) | MinIO community images were retired upstream in 2025–2026. Candidates: SeaweedFS or Garage locally; managed S3-compatible storage per OD-07 later | Phase 1 stack has no object storage (nothing stores files yet) | Phase 2 | Light |

## Status summary (2026-12-12)
- **Approved / resolved:** OD-03b, OD-04, OD-05, OD-08, OD-09, OD-16, OD-17, OD-18, OD-21, OD-22, OD-23, OD-24, OD-25, OD-26, OD-27, OD-28.
- **Phase 1:** started 2026-12-12 with the owner's approval. OD-04, OD-05, OD-08, OD-16, OD-17 approved 2026-12-12.
  OD-18 approved 2026-12-12 (team roles; closed beta March 2027, launch April–May 2027, flexible). OD-09 approved 2026-12-12 (SVG + CSS for MVP, Lottie Light later).
- **Open, later phases:** OD-29 (Phase 2), OD-01, OD-02, OD-03, OD-06, OD-07, OD-10–OD-15, OD-19, OD-20.

## Analysis of OD-21 … OD-28 (excluding OD-26) — historical, decisions above are final

| ID | Problem | Options | Recommendation | Technical justification | Security / child-safety implications | Estimated cost | MVP impact | Reversible? |
|---|---|---|---|---|---|---|---|---|
| OD-21 | Final UI palette | **Approved by owner 2026-12-12:** Design Package v1 is the main palette; `#5B36C9` primary action, `#857DA0` input/control border, `#514B68` placeholder text; earlier palette colors only as contrast-checked accents | DESIGN_SYSTEM §2 | — | **Approved** |
| OD-22 | Streak counters can pressure children | A: none; B: weekly days-learned stat; C: classic streaks | **A + optional neutral B stat** (owner decided) | Stat derived from learning events; no reward rules needed | Removes compulsive-use pressure | None | Slightly less engagement hooks | Yes |
| OD-23 | Upsell shown to children | A: parent portal only; B: child app with parent gate | **A** (owner decided) | Billing UI lives in `parents`/`billing` modules only | Avoids manipulative monetization to minors | None | None | Yes |
| OD-24 | Content hierarchy order | **Approved by owner 2026-12-12:** Subject → Course → Module → Topic → Lesson (uz: Fan → Kurs → Modul → Mavzu → Dars) | PRD FR-020, DATABASE §4, UI_SCREENS 05 | — | **Approved** (closes C8) |
| OD-25 | MVP subjects | **Approved by owner 2026-12-12:** MVP includes only subjects in the official exam specification of the relevant academic year, verified through OD-01; subjects are configurable data; additional subjects may be added later as general educational content | PRD FR-028; OD-01 verification status unchanged | — | **Approved** (closes C9) |
| OD-27 | State symbols and flags in mockups | A: remove; B: keep | **A** (owner decided) | Illustration and i18n component change only | Avoids implying official affiliation | None | None | Yes |
| OD-28 | "Kutubxona" (Library) | **Approved by owner 2026-12-12:** removed from MVP navigation; published lessons open through the learning roadmap; Library scope revisited at P2 | PRD §3.2, UI_SCREENS | P2 review | **Approved** (closes C13) |
