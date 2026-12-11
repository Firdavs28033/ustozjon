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
| OD-21 | Final palette: design package v1 (`#5B36C9` brand) vs master-prompt palette (`#6366F1`) | Package v1 as main UI palette; earlier colors as accents | Package is newer owner input and passes AA | Phase 1 | Yes |
| OD-22 | Day streaks shown in mockups | "Days learned this week", no loss messaging | Avoid punitive engagement | Phase 5 | Yes |
| OD-23 | "Premium" upsell in child screens | Remove from child app; parent portal only | No manipulative monetization toward children | Phase 5/8 | Yes |
| OD-24 | Content hierarchy order (package: course → subject; Phase 0: subject → course) | Keep Subject → Course → Module → Topic → Lesson | Subjects span courses; reversible until Phase 2 | Phase 2 | Yes |
| OD-25 | Extra subjects in mockups ("Oʻqish va tahlil", "Ona tili") beyond official spec subjects | Allowed as content data; not labelled as exam subjects unless the spec includes them | Content scope | Phase 2 | Yes |
| OD-26 | Mascot and illustration provenance/licence (mockup art) | Use as direction only until rights confirmed in writing | IP risk | Before Phase 3 assets | Yes |
| OD-27 | Flags, state symbols, "Prezident maktabi" building imagery | Not used; text language labels; generic goal castle | Avoid implying official affiliation | Phase 1 | Yes |
| OD-28 | "Kutubxona" (Library) section seen in mockups | Not in MVP; define scope if wanted | Scope control | Phase 2+ | Yes |
