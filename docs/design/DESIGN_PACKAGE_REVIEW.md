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
- Package color tokens are the **approved UI palette** (OD-21) (all text pairs measured ≥ 4.5:1; see DESIGN_SYSTEM §2).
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

## 4. Conflicts with Phase 0 requirements — resolution status (final, 2026-12-12)
Owner decisions of 2026-12-12 are marked **Resolved (owner)**.

| # | Mockup element | Conflict | Resolution | Status |
|---|---|---|---|---|
| C1 | National flag and "PREZIDENT MAKTABI" building with flag (01, 06) | Could imply official government affiliation | Remove all such imagery; generic "goal castle" illustration | **Resolved (owner)** — OD-27 |
| C2 | Country flags as language icons | Languages ≠ countries; sensitivity | Text selectors `O‘zbekcha` / `Русский` | **Resolved (owner)** — OD-27 |
| C3 | "Premium" upsell in student sidebar (02, 04) | Monetization aimed at children | Subscription offers and payment controls only in the parent portal | **Resolved (owner)** — OD-23 |
| C4 | Leaderboard by XP with name + initial (04) | Rankings must be knowledge-based; child privacy | Competitive rankings use U-Rating; public profiles use safe pseudonyms | **Resolved (owner)** |
| C5 | "12 / 7 kunlik seriya" streaks (01, 06) | Punitive/manipulative engagement | Streak mechanics removed; neutral "days learned this week" statistic may be shown without rewards or loss messages | **Resolved (owner)** — OD-22 |
| C6 | LIVE participant counter, "starts in 02:36", tournament countdowns (04) | Artificial urgency, FOMO | No promotional countdowns or urgency counters; timers only where objectively required (exam attempts, active competitive rounds, and the start of an event the learner has joined) | **Resolved (owner)** |
| C7 | Parent control "Muloqot va jamoa" (06) | No messaging/community for children | Control removed from MVP | **Resolved (owner — accepted correction)** |
| C8 | Hierarchy course → subject (spec 05) | Phase 0 uses Subject → Course | Subject → Course → Module → Topic → Lesson confirmed | **Resolved (owner)** — OD-24 |
| C9 | Extra subjects "O‘qish va tahlil", "Ona tili" | Not in official exam spec subjects | MVP limited to subjects verified in the official spec via OD-01; others later as general content data | **Resolved (owner)** — OD-25 |
| C10 | Mockup 03 shows both languages at once | Single active UI language rule | One UI language at a time | **Resolved (owner — accepted correction)** |
| C11 | "AI bilan ishlash" in Studio (05) | AI authoring is P2 | Shown only when `ai_authoring` flag is on | **Resolved (accepted correction)** |
| C12 | AI tutor as video call with "Onlayn" + hang-up (02) | AI must clearly identify as AI | Visible "AI" badge; "AI yordamchi" status; mic only when STT enabled | **Resolved (accepted correction)** |
| C13 | "Kutubxona" (Library) nav item | Not in feature inventory | Removed from MVP navigation; lessons open via roadmap; revisit at P2 | **Resolved (owner)** — OD-28 |
| C14 | Arena win → +300 XP mission (04) | XP rewards learning; rating from competition | Missions do not reward wins with XP; reward values are configuration | **Resolved (accepted correction)** |

Summary: **14 resolved, 0 open** (final, 2026-12-12).

### 4.1 Input border correction — component state verification
Measured against all four surfaces (`#FFFFFF`, `#F7F5FF`, `#EDE6FF`, `#E6F4FF`); requirement ≥ 3:1 for control
boundaries (WCAG 1.4.11) and ≥ 4.5:1 for text.

| State | Color | surface / canvas / violet / sky | Result |
|---|---|---|---|
| Default border | `#857DA0` | 3.86 / 3.58 / 3.19 / 3.45 | ✔ ≥ 3:1 on all |
| Hover border | `#6E6790` | 5.24 / 4.86 / 4.33 / 4.68 | ✔ |
| Focus ring (2 px, with 2 px surface offset) | `#5B36C9` | 7.46 / 6.91 / 6.17 / 6.66 | ✔ (offset needed on brand-filled buttons: ring vs button only 1.26) |
| Error border + text | `#A42536` | 7.25 / 6.72 / 5.99 / 6.47 | ✔ (always paired with an error message) |
| Correct/selected-success | `#146443` | 7.16 / 6.63 / 5.92 / 6.39 | ✔ (paired with icon + text) |
| Checked fill + white check | `#5B36C9` / white | 7.46 | ✔ |
| Disabled | `#DAD4EC` | 1.44 / 1.33 / 1.19 / 1.28 | Exempt (WCAG excludes inactive controls); also show disabled state with text/`aria-disabled` |
| Placeholder text (first proposal `#6E6790`) | — | 4.33 on violet | ✘ → use `ink-muted #514B68` (≥ 6.79 on all) |
**Adopted:** `#857DA0` default control border with the states above; placeholder uses `#514B68`.

## 5. Originality and asset provenance
Owner statement (2026-12-12): the mockups were generated with OpenAI ChatGPT image generation for Ustozjon; commercial
use intended subject to law and third-party rights; no guarantee of exclusivity or non-infringement. Recorded in
[`ASSET_PROVENANCE.md`](ASSET_PROVENANCE.md) with an asset inventory. PNGs stay outside the public repository and are
design guidance only, not production assets.

## 6. Feature and phase impact
No priority changes were made; mockups depict features from P0 to P3 on single screens. `UI_SCREENS.md` marks
which elements are available at which phase and behind which flag, so unfinished features are hidden rather than
shown as working.
