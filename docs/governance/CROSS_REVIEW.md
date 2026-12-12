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

## 6. Second review — after design package and owner decisions (2026-12-12)
| Check | Method | Result |
|---|---|---|
| Owner design decisions reflected | Manual review of PRD §3.1a, FR-104, FR-105, DESIGN_SYSTEM §0/§10, GAMIFICATION §4/§7, CHILD_SAFETY §5, ROADMAP AC1-10/AC3-6/AC5-6, TRACEABILITY §4 | Done |
| 14 design package conflicts | DESIGN_PACKAGE_REVIEW §4 | 11 resolved, 3 open (C8 → OD-24, C9 → OD-25, C13 → OD-28) |
| Input border correction across component states | Contrast script on 4 surfaces × 8 states | Pass; placeholder color changed to `#514B68` (first proposal failed on pale violet at 4.33) |
| PRD FR priorities vs feature inventory | Script mapping every FR to features | 10 FRs were not referenced by any feature → mapped. FR-243 changed P0 → P1 (pricing is needed for launch, not beta). Remaining differences are intentional: FR-060 and FR-121 list sub-item priorities inline (image P1, audio/interactive P2, friend/group boards P2) |
| Feature counts | Parser over FEATURE_INVENTORY; grep in CHANGELOG, PHASE_0_REPORT, CROSS_REVIEW | 66 = 33 P0 + 21 P1 + 8 P2 + 4 P3, identical everywhere |
| Screen spec phases vs inventory | Script | One mismatch (F-61 tournaments) fixed: Phase 12 everywhere |
| Binary/private assets in git | `git ls-files` for image, font, video, archive extensions | None tracked; mockup PNGs only in private project storage |
| Secrets | Pattern grep (cloud keys, private keys, GitHub/Slack/Google tokens) | None |
| Real personal data | Grep for phone formats, personal e-mail domains, mockup sample names | None in tracked files. Commit author metadata includes the owner's own Git identity on the owner's initial commit (pre-existing, not personal data of users) |
| Copyrighted third-party content | Manual review | Only short factual summaries with links to sources; no copied exam questions, texts or images |

## 7. Final review — owner approval of Phase 0 and OD-21/24/25/28 (2026-12-12)
§6 reflects the state before these approvals. Final state:

| Check | Method | Result |
|---|---|---|
| Decisions recorded | OPEN_DECISIONS rows + status summary | OD-21, OD-24, OD-25, OD-28 approved; Phase 1 blockers OD-04/05/08/16/17/18 open; OD-07 later phase |
| Design conflicts | Parser over DESIGN_PACKAGE_REVIEW §4 | 14 resolved, 0 open |
| Hierarchy consistency | grep for course→subject wording | PRD FR-020, DATABASE §4, UI_SCREENS 05 all use Subject → Course → Module → Topic → Lesson |
| Subject scope | PRD FR-028, DATABASE `subject`, AI_POLICY, UI_SCREENS | All refer to subjects verified via OD-01; OD-01 itself unchanged (open) |
| Library | PRD §3.2, UI_SCREENS navigation note | Not in MVP navigation |
| Palette ambiguity | DESIGN_SYSTEM §2 rewritten | One approved UI palette; earlier colors limited to measured accent uses; old `primary-600/700` shades and old semantic token values removed |
| Phase status | ROADMAP, PHASE_0_REPORT, CHANGELOG, README, CLAUDE.md | "Phase 0 approved; Phase 1 not authorized" stated consistently |
| Links, OD IDs, AC IDs, FR↔feature mapping, feature counts | Scripts | No broken links; no undefined IDs; all FRs mapped; 66 = 33/21/8/4 |
| Docs-only change | `git diff --name-only` | Only `.md` files changed |
