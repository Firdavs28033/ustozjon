# Changelog

All notable changes to this project are documented here. Format based on Keep a Changelog.

## [Unreleased] — Phase 0 (branch `phase-0/discovery`)
**Status (2026-12-12): Phase 0 approved by the owner. PR #1 open, not merged. Phase 1 not authorized.**
### Decided
- OD-21 palette (Design Package v1), OD-24 hierarchy (Subject → Course → Module → Topic → Lesson), OD-25 MVP subjects
  (verified official spec subjects only), OD-28 no Library in MVP. Design conflicts: 14 resolved, 0 open.
### Added
- Product requirements, feature inventory (66 features: 33 P0, 21 P1, 8 P2, 4 P3) and traceability matrix.
- Technical specification with dependency version policy; architecture with 11 proposed ADRs.
- Initial database schema, API contract outline and authorization matrix.
- Bilingual content architecture, design system (with measured color contrast), gamification and ranking rules.
- AI tutor architecture and policy; video and live classroom architecture.
- Security threat model, child safety policy, content policy, test strategy.
- Phased roadmap with acceptance criteria, deployment plan, budget (zero approved, zero spent).
- Risk register, open decisions register, exam source log, cross-review log, Phase 0 report.
- CLAUDE.md with the owner's permanent engineering rules.
- Repository ignore rules.
- Design package v1 review: adopted tokens/layout/motion rules, screen specs (`docs/design/UI_SCREENS.md`),
  conflicts and accessibility findings (`docs/design/DESIGN_PACKAGE_REVIEW.md`), OD-21…OD-28, R-21.
- Owner design decisions (2026-12-12) applied across PRD, design system, gamification, child safety, roadmap and
  traceability; asset provenance inventory (`docs/design/ASSET_PROVENANCE.md`); conflict resolution status;
  analysis of OD-21…OD-28; second cross-review.
### Changed
- FR-243 (pricing) priority P0 → P1; F-61 phase set to 12; placeholder text color `#514B68`.
### Notes
- No application code; no tests run; nothing deployed; no spending.
