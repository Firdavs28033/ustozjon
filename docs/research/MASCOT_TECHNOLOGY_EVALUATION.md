# AI Ustozjon mascot — technology evaluation (OD-09)

Status: **decided — owner approved the strategy on 2026-12-12 (OD-09, see §7).** Measured 2026-12-12.

## 1. What the mascot must do

- Appear on student screens (home, lesson feedback, results) as the friendly face of Ustozjon and, later, of the
  AI tutor (Phase 6; AI stays disabled until approved, see `AI_POLICY.md`).
- A few states: idle, happy/celebrate, thinking, encourage (after a wrong answer), wave. No manipulative states
  (no sadness to push streaks or purchases — owner decision 2026-12-12).
- Run smoothly on low-end Android phones on slow mobile networks and keep the JS budget (NFR-04: ≤250 KB JS gzip
  on first load; current app ≈101–104 KB, see `docs/quality/LIGHTHOUSE_PHASE_1.md`).
- Respect `prefers-reduced-motion`; always have a static image fallback; never block learning if it fails to load.
- Be original artwork with clear licence/provenance (`docs/design/ASSET_PROVENANCE.md`); no government imagery.

## 2. Candidates and measured runtime cost

Sizes are from the published npm tarballs (`npm pack`), gzip -9 measured locally. Licences from npm metadata.

| Option | Package / version | Licence | JS (gzip) | WASM (gzip) | Notes |
|---|---|---|---|---|---|
| Static SVG + CSS | none | — | 0 KB | — | 2–8 KB per pose SVG; CSS transitions only |
| Lottie (SVG renderer, light) | `lottie-web` 5.13.0 `lottie_light.min.js` | MIT | 46 KB | — | No expressions; SVG/canvas |
| Lottie (full) | `lottie-web` 5.13.0 `lottie.min.js` | MIT | 76 KB | — | Expressions use `eval`-like code paths (CSP concern) |
| dotLottie | `@lottiefiles/dotlottie-web` 0.83.2 | MIT | 31 KB | 481 KB | ThorVG WASM; state machines; worker |
| Rive (lite) | `@rive-app/canvas-lite` 2.59.0 | MIT runtime | 129 KB* | 371 KB | State machines; no text/layout features |
| Rive (full) | `@rive-app/canvas` 2.59.0 | MIT runtime | 162 KB* | 979 KB | Full feature set |

\* published, non-minified-for-size bundle; a production bundle is smaller, but the WASM dominates either way.

## 3. Authoring tool cost (budget is $0)

- **Rive:** the runtime is MIT, but per Rive's pricing page the **Free plan is described "for learning and personal
  projects" and exports carry a Rive splash screen; production use is the paid Cadet plan (listed $17/seat/month or
  $108/seat/year)**. Adopting Rive therefore needs spending approval (`BUDGET.md`). Source:
  <https://rive.app/docs/account-admin/pricing> (checked 2026-12-12; prices change).
- **Lottie:** can be authored with free, open-source **Glaxnimate** (KDE, GPL-3 editor; the exported JSON is ours)
  <https://apps.kde.org/glaxnimate>. After Effects + Bodymovin or LottieFiles paid tiers are optional, not required.
- **SVG:** any vector editor (Inkscape is free).

## 4. Assessment

| Criterion | Static SVG + CSS | Lottie light | dotLottie | Rive |
|---|---|---|---|---|
| First-load cost on low-end Android | Best | Good (lazy-load 46 KB) | Weak (≈0.5 MB WASM) | Weak (0.5–1.1 MB) |
| Interactivity / state machines | Minimal | Manual (segments) | Yes | Best |
| Reduced-motion / static fallback | Native | Easy (render frame 0 as SVG) | Easy | Easy |
| CSP (`script-src` without `unsafe-eval`) | OK | OK (light build has no expressions) | Needs `wasm-unsafe-eval` | Needs `wasm-unsafe-eval` |
| Authoring cost | $0 | $0 (Glaxnimate) | $0 | Paid plan for production |
| Vendor lock-in | None | Low (open JSON format) | Low | Medium (`.riv` editor is proprietary) |

## 5. Recommendation

1. **MVP (Phases 2–4): static SVG mascot poses + small CSS transitions**, with `prefers-reduced-motion` honoured.
   Zero runtime cost, zero spend, works everywhere. Wrap it in one `<UstozjonMascot :pose>` component so the
   renderer can change later without touching screens.
2. **When animation is wanted (after closed beta feedback): Lottie with `lottie_light`**, lazy-loaded only on
   screens that show the mascot, authored in Glaxnimate, poster frame as SVG fallback. Measure on a real low-end
   Android device before enabling by default (feature flag `mascot_animation`).
3. **Rive only if** rich interactive state machines become a product requirement **and** the owner approves the
   paid plan. Re-measure WASM cost then.

Not decided here (owner/head teacher): mascot character design, name usage and the artist/licence. Until then no
mascot artwork is committed (the design-package mockups stay reference-only).

## 6. Risks

- Mascot artwork provenance (AI-generated mockups are reference only) — a licence/provenance check is needed before any artwork is used.
- An animated mascot can distract young learners; the head teacher should approve where it appears.

## 7. Owner decision (2026-12-12)

- **MVP:** original SVG mascot illustrations with lightweight CSS animations.
- **Later:** lazy-loaded Lottie Light animations.
- **Rive:** deferred until a justified requirement and explicit budget approval. **Three.js:** deferred to future
  advanced 3D functionality.
- Build a reusable, renderer-independent `UstozjonMascot` component **when an approved phase scope requires it**
  (not in Phase 1). Semantic states: `idle`, `greeting`, `thinking`, `speaking`, `listening`, `teaching`,
  `celebrating`, `encouraging`, `resting`.
- Requirements: static fallback; `prefers-reduced-motion`; original artwork; consistent character identity;
  documented asset provenance; no manipulative engagement mechanics; low-end Android compatibility; hooks for future
  TTS and lip-sync (`speaking` state driven by an external audio/viseme source); no paid assets or services without
  approval; preserve Ustozjon's original visual identity.
