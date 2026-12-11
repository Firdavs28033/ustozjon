# Open Decisions Register

Each decision has a **safe, reversible default** used for planning until the owner decides. "Needed by" = the phase
that is blocked without a decision.

| ID | Decision | Proposed default | Why | Needed by | Owner approval? |
|---|---|---|---|---|---|
| OD-01 | Official Presidential School exam format for the target academic year | Enter as `ExamTemplate` only after HEAD_TEACHER/owner verifies the official PDF; until then sample template labelled UNVERIFIED | Non-negotiable 11; sources in EXAM_SOURCES.md | Phase 4 | Yes |
| OD-02 | Which academic year(s) to support first (2026/2027 spec published; 2027/2028 unknown) | Build template per year; start with latest official | Rules change yearly | Phase 4 | Yes |
| OD-03 | Add Uzbek Cyrillic locale? | Not at launch; architecture supports it | Scope control | Phase 10 | Yes |
| OD-03b | Content fallback when a lesson lacks the child's locale | **Resolved by design package v1:** label available language + explicit choice; never silent | Owner input | Phase 2 | Done (confirm in review) |
| OD-04 | Parent primary sign-up method | Phone + OTP (mock sink in dev), e-mail optional | Phones are ubiquitous in Uzbekistan; SMS cost needs approval | Phase 1 | Yes |
| OD-05 | Child login method | Parent-created username + 6-digit PIN, plus "log in from parent's device" handoff | Children have no phone/e-mail; usable by 9-year-olds | Phase 1 | Yes |
| OD-06 | AI monthly budget and per-child quotas | AI disabled until budget set; default quota proposal 30 msgs/day | Cost control | Phase 6 | Yes (spending) |
| OD-07 | Production hosting location/provider | Decide after legal review; dev is local only | Personal data localization rules (SECURITY §6) | Phase 9 (staging) | Yes (spending + legal) |
| OD-08 | Font family | Self-hosted OFL font verified for U+02BB and Cyrillic (Nunito/Inter candidates) | Uzbek glyph support, privacy | Phase 1 | Light |
| OD-09 | Mascot animation technology (Rive vs Lottie) and mascot design | Phase 1 spike; static SVG fallback | Performance on low-end Android | Phase 1–3 | Yes (design cost) |
| OD-10 | Pricing, free tier and plans | Not defined; billing built as configuration with no prices | Do not invent pricing | Phase 8 | Yes |
| OD-11 | League thresholds | Percentile bands recomputed nightly | Robust as population grows | Phase 5 | Yes |
| OD-12 | Content team (who authors/translates/reviews, how many) | Owner to confirm | Drives Phase 2 timeline | Phase 2 | Yes |
| OD-13 | What parents see of AI conversations | Summaries + flagged items, not full transcripts by default | Balance child trust and parent oversight | Phase 6 | Yes |
| OD-14 | Safeguarding escalation protocol (disclosure of harm) | Supportive response + moderator flag; no automatic external reporting until legal/child-protection advice | Legal and ethical complexity | Phase 6 | Yes + legal |
| OD-15 | Redis vs Valkey for production | Valkey or Redis per licence review; dev uses either | Licence terms differ | Phase 10 | Light |
| OD-16 | Error tracking/monitoring tooling | Self-hosted or free tier, no spend | Budget | Phase 1 | Light |
| OD-17 | Bot protection for auth/OTP | Throttles + progressive challenges; avoid third-party CAPTCHA that tracks children | Privacy | Phase 1 | Light |
| OD-18 | Team size, timeline and phase durations | Owner to provide | Needed to estimate schedule | Phase 1 planning | Yes |
| OD-19 | Repository visibility (currently public by owner's choice) | Keep secrets out; owner plans to make it private later | Public repo exposes docs and future code | Any time | Owner |
| OD-20 | Geographic scope (Uzbekistan only?) | Uzbekistan only at launch | Avoid foreign child-privacy regimes initially | Phase 9 | Yes |
| OD-21 | Final palette: design package v1 (`#5B36C9` brand) vs master-prompt palette (`#6366F1`) | Package v1 as main UI palette; earlier colors as accents | Package is newer owner input and passes AA | Phase 1 | **Open** (input border correction already approved 2026-12-12) |
| OD-22 | Day streaks shown in mockups | **Resolved 2026-12-12:** no streak mechanics; optional neutral "days learned this week" | Owner decision | — | Done |
| OD-23 | "Premium" upsell in child screens | **Resolved 2026-12-12:** subscription offers and payment controls only in parent portal | Owner decision | — | Done |
| OD-24 | Content hierarchy order (package: course → subject; Phase 0: subject → course) | Keep Subject → Course → Module → Topic → Lesson | Subjects span courses; reversible until Phase 2 | Phase 2 | **Open** |
| OD-25 | Extra subjects in mockups ("O‘qish va tahlil", "Ona tili") beyond official spec subjects | MVP: only subjects in the verified official spec (OD-01); others later as content data, never labelled exam subjects | Content scope, R-07 | Phase 2 | **Open** |
| OD-26 | Mascot and illustration provenance/licence (mockup art) | **Resolved 2026-12-12:** OpenAI ChatGPT-generated references, recorded in `design/ASSET_PROVENANCE.md`; reference only; PNGs outside public repo | Owner statement | — | Done (residual risk R-21) |
| OD-27 | Flags, state symbols, "Prezident maktabi" building imagery | **Resolved 2026-12-12:** removed; text selectors `O‘zbekcha` / `Русский` | Owner decision | — | Done |
| OD-28 | "Kutubxona" (Library) section seen in mockups | Not in MVP; define scope if wanted | Scope control | Phase 2+ | **Open** |

## Analysis of OD-21 … OD-28 (excluding OD-26)

| ID | Problem | Options | Recommendation | Technical justification | Security / child-safety implications | Estimated cost | MVP impact | Reversible? |
|---|---|---|---|---|---|---|---|---|
| OD-21 | Two palettes exist (master prompt vs package v1) | A: package v1 as main + earlier as accents; B: master-prompt palette with darker text shades; C: new palette | **A** | All package text pairs measured ≥ 4.5:1; earlier `#6366F1` fails 4.5:1 for body text; tokens make later change cheap | Better legibility for children; no safety effect | No external cost; design time only | None (token values only) | Yes — tokens |
| OD-22 | Streak counters can pressure children | A: none; B: weekly days-learned stat; C: classic streaks | **A + optional neutral B stat** (owner decided) | Stat derived from learning events; no reward rules needed | Removes compulsive-use pressure | None | Slightly less engagement hooks | Yes |
| OD-23 | Upsell shown to children | A: parent portal only; B: child app with parent gate | **A** (owner decided) | Billing UI lives in `parents`/`billing` modules only | Avoids manipulative monetization to minors | None | None | Yes |
| OD-24 | Package says course → subject; Phase 0 says subject → course | A: Subject → Course → Module → Topic → Lesson; B: Course → Subject → …; C: configurable tree | **A** | A subject (e.g. Mathematics) spans several courses and competencies; mastery and ranking are per subject, so subject as the root keeps reporting simple. C adds complexity without need | None | None | Defines Phase 2 schema | Yes until Phase 2 data exists; costly afterwards |
| OD-25 | Mockups include subjects not in the official Presidential School spec | A: allow as general content, not labelled as exam subjects; B: only exam-spec subjects at MVP; C: add as full exam subjects | **B for MVP, A later** | Fewer subjects = less bilingual content to author and review (R-07); subjects are data so adding later needs no code | Prevents misleading "exam subject" claims | None for code; content production cost per subject (unknown) | Narrower MVP content scope | Yes |
| OD-27 | State symbols and flags in mockups | A: remove; B: keep | **A** (owner decided) | Illustration and i18n component change only | Avoids implying official affiliation | None | None | Yes |
| OD-28 | "Kutubxona" (Library) nav item not in inventory | A: not in MVP; B: MVP library of published lessons/glossary; C: downloadable materials (PDF) | **A**, revisit as P2 | Published lessons are already browsable through roadmap; downloads add copyright and storage work | Downloadable files raise copyright and file-safety questions | None now; storage cost if C | Keeps MVP scope | Yes |
