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

### 2.0 Approved palette — Design Package v1 [CONFIRMED, OD-21 approved by owner 2026-12-12]
Design Package v1 is **the** UI palette. `#5B36C9` is the primary action color, `#857DA0` the input/control border and
`#514B68` the placeholder text color. Contrast measured with the WCAG relative-luminance formula; details and
component-state verification in [`design/DESIGN_PACKAGE_REVIEW.md`](design/DESIGN_PACKAGE_REVIEW.md) §3 and §4.1.

| Role | Token | Hex | Measured |
|---|---|---|---|
| Primary action (white text) | `brand` | `#5B36C9` | white on it 7.46 ✔ |
| Primary action hover | `brand-hover` | `#4B29B0` | 9.36 ✔ |
| Ink / muted ink | `ink`, `ink-muted` | `#211B3D` / `#514B68` | 15.10 / 7.61 on canvas ✔ |
| Canvas / surface | `canvas`, `surface` | `#F7F5FF` / `#FFFFFF` | — |
| Border (decorative cards/dividers only) | `border` | `#DAD4EC` | 1.44 — never for control boundaries |
| Input/control border | `border-control` | `#857DA0` | 3.19–3.86 on all surfaces ✔ (≥ 3:1 non-text) |
| Input/control border hover | `border-control-hover` | `#6E6790` | 4.33–5.24 ✔ |
| Placeholder text | `text-placeholder` (= `ink-muted`) | `#514B68` | ≥ 6.79 on all surfaces ✔ |
| Focus ring (2 px + 2 px surface offset) | `focus-ring` | `#5B36C9` | 6.17–7.46 ✔ |
| Pale violet / sky surface | `surface-violet`, `surface-sky` | `#EDE6FF` / `#E6F4FF` | muted ink on them ≥ 6.79 ✔ |
| Success / warning / danger ink | `success`, `warning`, `danger` | `#146443` / `#805200` / `#A42536` | 7.16 / 6.72 / 7.25 on white ✔ |
| Celebration accents (fills with dark text only) | `accent-gold`, `accent-sky`, `accent-lilac` | `#FFCA53`, `#8CCEFF`, `#BB9CFF` | ink on them ≥ 7.23 ✔; white on gold 1.52 ✘ |

### 2.1 Accent set from the earlier proposal (illustrations, subjects, charts only)
The master-prompt colors are **not** UI action or text colors. They may be used as accents (world illustrations,
subject color coding, chart series, decorative fills) only in contrast-checked combinations:

| Accent | Hex | Allowed use (measured) |
|---|---|---|
| Indigo | `#6366F1` | Shapes/large display text only (4.47 on white — fails 4.5:1 for body text) |
| Green | `#22C55E` | Fills with dark ink text (ink on it ≥ 6.4) |
| Amber | `#FBBF24` | Fills with dark ink text (≥ 8.7) |
| Sky | `#38BDF8` | Fills with dark ink text (≥ 6.8) |
| Purple | `#A855F7` | Shapes/large display text only (3.96 on white) |
| Orange | `#FB923C` | Fills with dark ink text (≥ 6.4) |
Any other combination must be measured (≥ 4.5:1 text, ≥ 3:1 non-text) before use. Color is never the only signal
(icons + text for correct/incorrect).

### 2.2 Semantic tokens
`color.bg.app` = canvas, `color.bg.card` = surface, `color.text.default` = ink, `color.text.muted` = ink-muted,
`color.text.placeholder` = `#514B68`, `color.action.primary` = brand, `color.border.control` = `#857DA0`,
`color.feedback.correct` = success (+ icon + text), `color.feedback.incorrect` = danger (+ icon + text, calm wording),
`color.reward` = accent-gold (dark text), `color.focus.ring` = brand.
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
