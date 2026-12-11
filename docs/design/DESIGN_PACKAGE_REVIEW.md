# Design Package v1 — Review

Received from the owner on 2026-12-11 (`Ustozjon_Design_Package.zip`, 10 files, ≈11.8 MB unpacked).
Reviewed against Phase 0 documents. The package is treated as owner input for **visual direction**; written
non-negotiables (master prompt) still take precedence where they conflict.

## 1. Contents
| File | Content |
|---|---|
| `README.md` | Package overview; six desktop UI concepts |
| `DESIGN_SYSTEM.md` | Visual direction, proposed tokens, type scale, layout, components, motion, localization rules |
| `PAGE_SPECIFICATIONS.md` | Behaviour and acceptance criteria for six screens |
| `CLAUDE_PROMPT.md` | Implementation instructions for a coding agent (implementation phase) |
| `mockups/01…06-*.png` | 1672×941 desktop mockups: student home, AI tutor, fractions lesson, rankings/competitions/games, Studio, parent dashboard |

## 2. What was adopted into Phase 0 docs
- Package color tokens become the **current palette proposal** (all text pairs measured ≥ 4.5:1; see DESIGN_SYSTEM §2).
- Type scale, spacing, radii, breakpoints (768 / 1200), app-shell layout, motion durations, component list.
- Screen-level behaviour and acceptance criteria → [`UI_SCREENS.md`](UI_SCREENS.md), mapped to features, phases and flags.
- Missing-translation behaviour: show the available language with a label and offer an explicit choice
  (replaces the earlier "hide the item" proposal; still no *silent* fallback).
- Package rules already consistent with Phase 0: server-authoritative scores/rewards/clock, XP/U-Coin/U-Rating
  labelled separately, video and live optional at launch, text tutor usable with microphone denied, ordered-list
  alternative to the map, reduced motion, single active UI language, deterministic labelled fixtures.
- `CLAUDE_PROMPT.md` is an **implementation** prompt. It is not executed in Phase 0; it will be used as input when
  the owner approves the relevant implementation phase. Its "first response" planning step is answered by this review
  and `UI_SCREENS.md`.

## 3. Accessibility check (measured)
| Pair | Ratio | Result |
|---|---|---|
| White on brand `#5B36C9` | 7.46 | ✔ AA/AAA body |
| White on brand hover `#4B29B0` | 9.36 | ✔ |
| Ink `#211B3D` on canvas `#F7F5FF` | 15.10 | ✔ |
| Muted ink `#514B68` on white / canvas / pale violet / sky | 8.22 / 7.61 / 6.79 / 7.33 | ✔ |
| Success / warning / danger ink on white | 7.16 / 6.72 / 7.25 | ✔ |
| Ink on celebration accents `#FFCA53` / `#8CCEFF` / `#BB9CFF` | 10.73 / 9.61 / 7.23 | ✔ (use dark text on accents) |
| White on `#FFCA53` | 1.52 | ✘ never put white text on yellow (mockup "Batafsil" yellow buttons use dark text — keep it so) |
| Border `#DAD4EC` on white | 1.44 | ✘ for **input/control boundaries** (WCAG 1.4.11 needs 3:1). Keep for decorative card borders; use `#857DA0` (3.86:1) for inputs, checkboxes, segmented controls |
Other observations from mockups: small 11–12 px secondary labels (e.g. mission and stat captions) are below the
package's own 14 px helper size — implement at ≥ 14 px; dense dashboards need the stacked mobile layout the spec describes (mockups are desktop only).

## 4. Conflicts with Phase 0 requirements and how they are handled
| # | Mockup element | Conflict | Resolution in docs |
|---|---|---|---|
| C1 | National flag and a "PREZIDENT MAKTABI" building with flag (01, 06) | Risk of implying official affiliation (non-negotiable positioning) | Do not use state symbols or official-looking school buildings; use a generic "goal castle" illustration. OD-27 |
| C2 | Country flags as language icons (all screens) | Languages ≠ countries; political sensitivity | Text labels `Oʻzbekcha` / `Русский` without flags. OD-27 |
| C3 | "Premium" upsell cards in the **student** sidebar (02, 04) | Manipulative monetization toward children | Subscription UI only in the parent portal behind a parent gate; no upsell in the child app. OD-23 |
| C4 | Public leaderboard ranked by **XP** with first name + surname initial (04) | U-Rating only; pseudonyms only | Package spec already marks XP figures illustrative; boards use U-Rating and moderated aliases |
| C5 | "12 / 7 kunlik seriya" day streaks (01, 06) | Risk of punitive engagement | Non-punitive "days learned this week" or streaks that never show loss. OD-22 |
| C6 | "LIVE … 1 248 oʻquvchi … boshlanishi 02:36" and tournament countdowns (04) | Pressure/FOMO patterns; Arena and tournaments are P2/P3 | Show only when flags are on; no ticking countdowns on home screens; neutral scheduled times |
| C7 | Parent control "Muloqot va jamoa" (communication & community) (06) | No messaging/community features exist or are planned for children | Remove from MVP; reintroduce only with a future, approved, moderated feature |
| C8 | Studio hierarchy "course → subject → module → topic → activity" (spec 05) | Phase 0 docs use Subject → Course → Module → Topic → Lesson | Keep Phase 0 order pending owner decision; "activity" = lesson item. OD-24 |
| C9 | Subjects "Oʻqish va tahlil", "Ona tili va oʻqish savodxonligi" (01, 05, 06) | Official 2026/2027 Presidential School specs list English, Mathematics, Thinking Skills | Subjects are data; adding others is a content decision, not tied to "exam format". OD-25 |
| C10 | Mockup 03 shows Uzbek and Russian text side by side | Package itself requires a single active UI language | Follow the written rule: one UI language at a time |
| C11 | "AI bilan ishlash" in Studio (05) | AI authoring is P2 (`ai_authoring`) | Show only when flag enabled |
| C12 | AI tutor framed as a video call with "Onlayn" status and hang-up button (02) | AI must clearly identify as AI; avoid implying a human on a call | Keep visible "AI" badge on avatar and header; replace "Onlayn" with "AI yordamchi"; microphone only when STT (P2) is enabled |
| C13 | "Kutubxona" (Library) navigation item (02, 03) | Not in Phase 0 feature inventory | Candidate feature, needs scope decision. OD-28 |
| C14 | Arena win grants +300 XP mission (04) | XP should reward learning; Arena affects U-Rating | Missions may reward *participation in practice*, not wins; reward values are configuration. Covered by GAMIFICATION rules |

## 5. Originality and asset provenance
- The mascot (cartoon boy with glasses), child avatars and world illustrations appear to be generated or stock-style
  3D cartoon art. **Provenance and licence are unknown** to the Phase 0 team. Before any of these images or the
  character design is used in the product, the owner must confirm who created them and that the rights allow
  commercial use and modification (OD-26). Generic 3D cartoon style is common; we did not identify a specific copied
  product, but this is not a legal clearance.
- Mockups contain sample names, scores and dates; they must not become production defaults (package rule).
- **The PNG mockups are not committed to this public repository** (unknown asset licence, state symbols, sample
  personal-looking names). They are kept in the project's private file storage and referenced by file name.

## 6. Feature and phase impact
No priority changes were made; mockups depict features from P0 to P3 on single screens. `UI_SCREENS.md` marks
which elements are available at which phase and behind which flag, so unfinished features are hidden rather than
shown as working.
