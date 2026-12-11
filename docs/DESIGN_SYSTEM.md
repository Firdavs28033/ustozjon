# Ustozjon — Design System

Status: Draft (Phase 0). Visual directions are **[PROPOSED]**; the owner provided initial colors as proposals.
All assets must be original. Nothing may be copied from existing educational products (no look-alike mascots,
layouts, icon sets or sounds).

## 0. Identity (owner decision, 2026-12-12) [CONFIRMED]
Ustozjon keeps a distinctive identity: an original friendly animated AI teacher mascot; child-friendly 2D and 3D
illustrations; an adventure-based learning roadmap; interactive educational games; large accessible buttons; colorful
visual feedback; knowledge leagues and competitions; Uzbek and Russian localization; responsive desktop, tablet and
mobile layouts; performance on low-end Android; reduced-motion support.
**The student app must feel like a high-quality educational adventure game, never a generic administrative
dashboard.** Ustozjon Studio and the Parent Portal stay professional and easy to use.

## 1. Principles
1. **Learning first** — motion and rewards support understanding; they never interrupt a task.
2. **Readable by a 9-year-old** — short sentences, large type, one main action per screen.
3. **Calm encouragement** — praise effort and strategy; mistakes are "not yet", never punishment.
4. **Honest UI** — unavailable features are not shown as working; no dark patterns, no fake urgency.
5. **Fast on cheap phones** — every animation and image has a performance budget.
6. **Two products, one family** — playful Student/Parent app; calm, dense, professional Studio.

## 2. Color

### 2.0 Current palette — Design Package v1 (owner, 2026-12-11) [PROPOSED, OD-21]
The owner's design package supersedes the earlier palette as the main proposal. Contrast measured with the WCAG
relative-luminance formula; details in [`design/DESIGN_PACKAGE_REVIEW.md`](design/DESIGN_PACKAGE_REVIEW.md) §3.

| Role | Token | Hex | Measured |
|---|---|---|---|
| Brand / primary action (white text) | `brand` | `#5B36C9` | white on it 7.46 ✔ |
| Brand hover | `brand-hover` | `#4B29B0` | 9.36 ✔ |
| Ink / muted ink | `ink`, `ink-muted` | `#211B3D` / `#514B68` | 15.10 / 7.61 on canvas ✔ |
| Canvas / surface | `canvas`, `surface` | `#F7F5FF` / `#FFFFFF` | — |
| Border (decorative) | `border` | `#DAD4EC` | 1.44 — decorative only |
| Control border (inputs, checkboxes) | `border-control` | `#857DA0` | 3.86 ✔ (≥ 3:1 non-text) — adopted by owner 2026-12-12 after state verification |
| Control border hover | `border-control-hover` | `#6E6790` | 5.24 ✔ |
| Placeholder text | `ink-muted` | `#514B68` | ≥ 6.79 on all surfaces ✔ |
| Pale violet / sky surface | `surface-violet`, `surface-sky` | `#EDE6FF` / `#E6F4FF` | muted ink on them ≥ 6.79 ✔ |
| Success / warning / danger ink | `success`, `warning`, `danger` | `#146443` / `#805200` / `#A42536` | 7.16 / 6.72 / 7.25 on white ✔ |
| Celebration accents (fills, dark text only) | `accent-gold`, `accent-sky`, `accent-lilac` | `#FFCA53`, `#8CCEFF`, `#BB9CFF` | ink on them ≥ 7.23 ✔; white on gold 1.52 ✘ |

The palette below (§2.1–2.2) remains available as an **illustration/accent set** for worlds, subjects and charts.

### 2.1 Earlier proposed palette (master prompt) and measured contrast
Contrast ratios computed with the WCAG 2.x relative-luminance formula (script run 2026-12-11).

| Token | Hex | On white | White text on it | Dark text (#1E293B) on it | Verdict |
|---|---|---|---|---|---|
| Primary | `#6366F1` | 4.47 | 4.47 | 3.27 | **Fails 4.5:1 for normal text** by a small margin. OK for large text (≥ 24 px / 18.66 px bold) and UI shapes (≥ 3:1). |
| Success | `#22C55E` | 2.28 | 2.28 | 6.42 | Not for text on white; use dark text on it. |
| Reward | `#FBBF24` | 1.67 | 1.67 | 8.76 | Fill only, with dark text. |
| Learning | `#38BDF8` | 2.14 | 2.14 | 6.83 | Fill only, with dark text. |
| AI | `#A855F7` | 3.96 | 3.96 | 3.70 | Large text/shapes only. |
| Adventure | `#FB923C` | 2.26 | 2.26 | 6.46 | Fill only, with dark text. |
| Background | `#F8FAFC` | — | — | — | — |
| Text | `#1E293B` | 14.63 | — | — | Excellent. |

### 2.2 Accessible derived shades [PROPOSED]
For text, links, and buttons with white labels, use the darker shade of each hue:

| Token | Hex | On white | White text on it |
|---|---|---|---|
| `primary-600` | `#4F46E5` | 6.29 | 6.29 ✔ |
| `primary-700` | `#4338CA` | 7.90 | 7.90 ✔ |
| `success-700` | `#15803D` | 5.02 | 5.02 ✔ |
| `learning-700` | `#0369A1` | 5.93 | 5.93 ✔ |
| `ai-600` | `#9333EA` | 5.38 | 5.38 ✔ |
| `adventure-700` | `#C2410C` | 5.18 | 5.18 ✔ |
| `reward-800` | `#92400E` | 7.09 | 7.09 ✔ |

**Rule:** the owner's 500-level colors are kept as the brand colors for illustrations, fills, progress bars and
large headings; text and primary buttons use the 600/700 shades. Color is never the only signal (icons + text for
correct/incorrect).

### 2.3 Semantic tokens
`color.bg.app`, `color.bg.card`, `color.text.default`, `color.text.muted`, `color.action.primary`,
`color.feedback.correct`, `color.feedback.incorrect` (use a warm, non-alarming red-orange with icon — `#B91C1C`
for text, `#FEE2E2` fill), `color.reward`, `color.ai`, `color.focus.ring` (`#4F46E5`, 3 px).
Tokens live in `packages/design-tokens` (JSON → Tailwind theme + CSS variables) so Studio and Flutter can share them.

## 3. Typography [PROPOSED]
- Design package v1 proposes **Inter** with body 16/24, helper 14/20, card headings 20/28, page headings 32/40 desktop
  and 26/34 mobile, tabular figures for clocks and scores. Adopted for Studio and Parent; the student reading area uses
  18 px body for lesson text (younger readers).
- Family: an open-licence font with full Uzbek Latin (`Oʻ oʻ Gʻ gʻ` with U+02BB) and Cyrillic coverage, e.g.
  **Nunito** or **Inter** (SIL OFL). Must be **self-hosted** (no third-party font CDN → privacy and offline). Verify
  glyph coverage for `ʻ` (U+02BB) and `’` before selecting. [OPEN OD-08]
- Student app scale: body 18 px (min 16), line-height 1.5; headings 24/30/36; buttons 18–20 px semibold.
- Studio scale: body 14–15 px, dense tables.
- Uzbek apostrophe handling: content editor normalizes `o'`, `o‘`, `oʻ` variants to `oʻ` (U+02BB) for display and search.

## 4. Layout and components
- Mobile-first. Breakpoints (design package v1): < 768 compact header + navigation drawer + stacked content;
  768–1199 sidebar with contextual rail folded into page flow; ≥ 1200 sidebar + main + optional contextual rail.
  Minimum supported width 360 px; layouts tolerate Russian label expansion.
- Touch targets ≥ 48×48 px in the child app, ≥ 44×44 px in Studio/Parent. Spacing 4, 8, 12, 16, 24, 32 px.
- Radii: 12 px inputs, 16–20 px cards, capsule badges. Mild shadows with clear borders.
- Shared app shell with role-specific sidebar, locale switch (text labels, no flags) and profile menu.
- Screen-level specifications: [`design/UI_SCREENS.md`](design/UI_SCREENS.md).
- Core child components: `AdventureMap`, `WorldCard`, `LessonCard`, `BigButton`, `ProgressRing`, `XPBar`,
  `RewardToast`, `QuestionRenderer` (per type), `MathBlock` (KaTeX), `Timer` (calm, no flashing; used **only** for exam
  attempts, active competitive rounds and the start of an event the learner has joined), `MascotBubble`,
  `LeaderboardRow` (pseudonym + avatar only), `ParentGate` (adult check before settings/links).
- Studio components: data table, split-pane translation editor, version diff, workflow status badge, flag toggle,
  import preview grid.

## 5. Mascot — "Ustozjon" requirements [PROPOSED]
The design package mockups (OpenAI ChatGPT image generation, see [`design/ASSET_PROVENANCE.md`](design/ASSET_PROVENANCE.md))
show a cartoon teacher character. They are **direction references only**; the production mascot is an original design
with its own documented provenance and a similarity review before use.

- **Original character**, commissioned or created in-house with full IP assignment to the owner. No resemblance to
  existing mascots (e.g. no green owl, no well-known cartoon styles).
- Friendly, culturally respectful, gender-neutral or owner-chosen; works at 48 px and full-screen.
- Clearly presented as an **AI helper** when speaking as the AI tutor (badge "AI" + color `ai`).
- States: idle, talking (mouth shapes for 5–8 visemes, used for simple lip-sync in Phase 6/11), thinking,
  celebrating (gentle), encouraging, pointing to whiteboard, sleeping (break reminder).
- Format: **Rive** (state machine, small runtime, interactive) preferred, **Lottie** fallback; static SVG fallback for
  reduced motion / low-end devices. Decision in Phase 1 spike based on runtime size and Android performance. [OPEN OD-09]
- Budget: mascot runtime + asset ≤ 150 KB gzip, lazy-loaded after first content paint.

## 6. Motion
- Durations 120–180 ms for hover/press, 200–250 ms for panels, ≤ 1.5 s for celebrations (earned events only); no
  infinite loops on learning screens. Avatar audio is always user-initiated; text chat works independently.
- `prefers-reduced-motion` and an in-app "calm mode" toggle disable non-essential motion and sound.
- No flashing > 3 times per second (photosensitivity).
- Sounds off by default in exams; optional elsewhere; always mutable.

## 7. Illustrated worlds (roadmap)
Each course roadmap is a sequence of themed "worlds" (e.g. Number Valley, Geometry Mountains, Logic Forest —
names are content, configured in Studio). Illustrations are lightweight SVG/WebP layers; the map degrades to a
vertical list on low-end devices or when "lite mode" is on.

## 8. Accessibility checklist
WCAG 2.2 AA text contrast; visible focus; keyboard operable; labels for all inputs; `lang` attribute per locale;
screen-reader text for math (KaTeX MathML output); timers announced; captions for all video; no information by
color alone; zoom to 200% without loss.

## 9. Low-end devices and bandwidth
- Image formats WebP/AVIF with sizes; SVG for icons; no autoplay video.
- "Lite mode" (auto when `navigator.connection.saveData` or slow effective type): disables map parallax, mascot
  animation and preloads.
- Performance budgets enforced in CI (Lighthouse CI): see TECHNICAL_SPEC NFR-04.

## 10. Child-safe UI patterns
- Parent gate before external links, settings, purchases and account linking.
- No chat UI between children. Reactions in Arena (Phase 11) are a fixed set of positive emotes.
- Leaderboards show pseudonym, avatar, league and rating only.
- No streak mechanics, artificial urgency or promotional countdowns [CONFIRMED 2026-12-12]. Countdown timers appear
  only where objectively required: exam attempts and competitive events (active rounds, start of a joined event).
- Subscription offers and payment controls appear **only in the parent portal** behind the parent gate [CONFIRMED].
- No national flags, state emblems or imagery implying official government affiliation [CONFIRMED]; the language
  selector shows text labels `O‘zbekcha` and `Русский` [CONFIRMED].
- Competitive rankings show U-Rating (never XP) with safe, moderated pseudonyms [CONFIRMED].

## 11. Deliverables in later phases
Phase 1: design tokens package, base components, i18n-ready layouts. Phase 2: Studio UI kit. Phase 3: adventure map.
Mascot production: separate creative task requiring owner approval (possible cost — see BUDGET.md).
