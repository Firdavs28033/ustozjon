# Phase 0 Cross-Review Log

Date: 2026-12-11. Reviewer: Phase 0 team (AI-assisted). Scope: all Phase 0 documents.

## 1. Automated checks performed
| Check | Method | Result |
|---|---|---|
| Relative links between documents | Python script resolving every `](path)` link | 3 links pointed to documents not yet written (this log and the Phase 0 report); both were then created. No other broken links. |
| Acceptance criteria referenced in traceability exist in roadmap | grep of `ACn-m` IDs | All referenced IDs exist |
| Open decision IDs referenced in docs exist in register | grep of `OD-nn` | OD-01…OD-18 and OD-03b referenced; all defined; OD-19, OD-20 added during review |
| Feature priority totals | Parsing FEATURE_INVENTORY table | 66 features: 33 P0, 21 P1, 8 P2, 4 P3 (initial hand count of P1/P2 was wrong and corrected) |
| Secret patterns in repository | grep for key/token/password patterns (see PR description) | No secrets found |
| Color contrast claims | WCAG luminance script | Values in DESIGN_SYSTEM are script output |

## 2. Contradictions found and fixed
| # | Finding | Fix |
|---|---|---|
| 1 | PRD called the four first game templates "MVP templates" while the game framework is P1 | PRD reworded to "Initial templates" |
| 2 | XP "soft cap" wording in GAMIFICATION was ambiguous (XP awarded or not?) | Clarified: no XP after daily cap; learning still updates mastery |
| 3 | CHILD_SAFETY lists an optional private first name; DATABASE `student_profile` lacked it | Added `first_name (optional, private, pii)` |
| 4 | TECHNICAL_SPEC NFR table skipped NFR-07 defined in PRD | Added NFR-07 row |
| 5 | SECURITY T11 says AI is not available during rated attempts; AI_POLICY did not state it | Added to AI_POLICY access controls |

## 3. Unnecessary complexity review
| Item | Decision |
|---|---|
| Table partitioning for `audit_event` / `learning_event` from early phases | **Removed** — start with plain tables; partition when measured volume requires |
| Two Nuxt apps (student/parent vs Studio) | Kept — security boundary (separate origin/CSP/cookie) and bundle size for children justify it (ADR-0006) |
| Transactional outbox | Kept — needed for exactly-once-effect rewards without an external broker (ADR-0002) |
| pgvector / Channels | Deferred to Phases 6 / 11; not installed earlier |
| Separate vector DB, Kafka, Kubernetes, GraphQL, event sourcing | Explicitly rejected (ARCHITECTURE §9) |

## 4. Missing requirements check (master prompt vs documents)
All §2 non-negotiables traced (TRACEABILITY §1). All §6 domains have a design section. All §11 documents exist.
Items intentionally left open: exam specification details (OD-01/02), pricing (OD-10), hosting location (OD-07),
providers for AI/speech/live/payments (approval needed), legal review list (SECURITY §6).

## 5. Known limitations of this review
- Performed by the same team that wrote the documents; an independent human review by the owner/head teacher is
  still required.
- Official exam specification PDFs were located but not analysed in detail (OD-01).
- Package versions are registry observations; compatibility is verified only in the Phase 1 spike.
