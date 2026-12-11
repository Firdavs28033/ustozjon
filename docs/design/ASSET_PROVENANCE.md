# Design Asset Provenance and Inventory

Status: maintained from Phase 0. Every visual, audio or font asset used or referenced by Ustozjon is listed here
before it is used. This document records facts provided by the owner; it is **not** a legal opinion.

## 1. Design Package v1 reference mockups

**Provenance (stated by the owner, 2026-12-12):** the six reference UI mockups were generated with OpenAI ChatGPT
image generation specifically for the Ustozjon project.

**Terms reference:** [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/). As summarized by the owner:
under OpenAI's applicable terms, the user owns generated output as between the user and OpenAI, to the extent
permitted by applicable law. Commercial use is intended, subject to applicable laws and third-party intellectual
property rights.

**Not implied:** this record is not a guarantee of exclusive copyright ownership, uniqueness or non-infringement.
AI-generated images may resemble existing works, and copyright protection for AI-generated output may be limited
under applicable law.

**Storage:** original PNGs are kept **outside the public repository** (owner's private project file storage,
`design-package-v1/mockups/`). Only their names and SHA-256 prefixes are recorded here to identify versions.

**Role:** design guidance only. They are **not production-ready frontend assets** and must not be sliced, traced or
shipped as UI images. Production UI is built as live, semantic components; production illustrations and the mascot
are created separately (see §3).

## 2. Asset inventory

| Asset name | SHA-256 (first 16) | Generation source | Intended usage | Rights and licence information | Third-party IP risks | Production readiness | Review status |
|---|---|---|---|---|---|---|---|
| `01-student-dashboard.png` | `5f0e6ccec3f16f99` | OpenAI ChatGPT image generation (owner) | Layout and visual-direction reference for student home | Owner's output under OpenAI Terms of Use, as between owner and OpenAI; no exclusivity guarantee | Contains a national flag and an official-looking "Prezident maktabi" building (removed by owner decision); generic 3D cartoon style may resemble other works; mascot design unverified for similarity | **Reference only — not production-ready** | Reviewed (Phase 0); conflicts C1, C2, C5 resolved by owner decision |
| `02-ai-tutor.png` | `706e99d9a1c0e7d3` | Same | Reference for AI tutor screen | Same | Mascot/character similarity unverified; Premium upsell removed (C3) | Reference only | Reviewed; C3, C12 resolved |
| `03-fractions-lesson.png` | `f5b42d7c36bc6034` | Same | Reference for lesson/practice screen | Same | Mascot similarity unverified; mixed-language UI not followed (C10) | Reference only | Reviewed; C10 resolved |
| `04-gamified-learning.png` | `51504403ec36e89d` | Same | Reference for rankings/competitions/games | Same | Child avatars and characters similarity unverified; sample names are fictional placeholders and must not be reused | Reference only | Reviewed; C3, C4, C6, C14 resolved |
| `05-teacher-studio.png` | `23edee4ede79ec07` | Same | Reference for Studio dashboard | Same | Low (mostly UI); sample teacher name is a placeholder | Reference only | Reviewed; C8, C9, C11 open/partly open (OD-24, OD-25) |
| `06-parent-dashboard.png` | `9e9aa2fde39b814a` | Same | Reference for parent portal | Same | National flag and government-style building (removed); sample names placeholders | Reference only | Reviewed; C1, C7 resolved |
| Design package text files (`README.md`, `DESIGN_SYSTEM.md`, `PAGE_SPECIFICATIONS.md`, `CLAUDE_PROMPT.md`) | — | Prepared for the owner (generation tool not stated) | Requirements input, adapted into `docs/` | Owner-provided project documents | None identified | Adopted into docs where consistent | Reviewed |

## 3. Production asset rules
1. The production **mascot** must be an original character (DESIGN_SYSTEM §5). It may take inspiration from the
   reference direction but needs its own design file, documented creator (person or tool), date and licence before use.
2. If AI image tools are used for production art: record tool, account owner, date, prompt summary and the applicable
   terms; run a similarity review against well-known educational mascots and characters; keep editable source files.
3. No national symbols, government emblems, official school buildings or third-party logos in any asset.
4. Fonts: open licence (e.g. SIL OFL), self-hosted, licence file stored with the font.
5. Icons and illustrations from libraries: record library name, version and licence.
6. Every new asset gets a row in this inventory with review status before it is merged.

## 4. Open items
- Similarity/clearance review of the final mascot design before Phase 3 production (R-21).
- Legal review of AI-generated asset ownership in Uzbekistan as part of the legal review list (SECURITY §6, item 7).
