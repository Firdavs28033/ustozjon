# Requirements Traceability Matrix

Links owner requirements → design documents → features → phase → verification.
Functional requirements (FR-xxx) are traced to features in [FEATURE_INVENTORY.md](FEATURE_INVENTORY.md) (column "FR refs").

## 1. Non-negotiable requirements (master prompt §2) [CONFIRMED]

| ID | Requirement | Design reference | Features | Phase | Verification |
|---|---|---|---|---|---|
| NFR-NN-01 | uz and ru localization from the beginning | CONTENT_LOCALIZATION §2, §6 | F-01 | 1 | AC1-6 catalog key parity, E2E in both locales |
| NFR-NN-02 | Uzbek Latin default | CONTENT_LOCALIZATION §2 | F-01 | 1 | AC1-6 E2E default-locale test |
| NFR-NN-03 | All UI strings localized | CONTENT_LOCALIZATION §6 | F-01 | 1+ | `no-raw-text` lint in CI |
| NFR-NN-04 | Independent content translations with approval states | CONTENT_LOCALIZATION §3, ADR-0003, DATABASE §4 | F-14 | 2 | AC2-3, AC2-4 |
| NFR-NN-05 | Teachers manage content via custom dashboard | ARCHITECTURE §3 (`cms`), ADR-0006, API_SPEC §3.7 | F-12, F-13, F-15, F-29, F-42 | 2–5 | AC2-1, AC4-1, AC5-5 |
| NFR-NN-06 | Recorded videos not available initially | MEDIA_AND_LIVE §1 | F-52 (P1, Phase 7) | 7 | Flag `video` off until Phase 7 |
| NFR-NN-07 | Fully usable without videos | ARCHITECTURE §4.3, PRD FR-047 | F-13, F-21 | 3 | AC3-4, AC7-4 |
| NFR-NN-08 | Future video & live without core rewrite | MEDIA_AND_LIVE §4, §6; lesson type registry | F-52, F-53 | 7, 12 | Interfaces exist; lesson type registry test |
| NFR-NN-09 | Server-enforced feature flags | TECHNICAL_SPEC §4.4 | F-08 | 1 | AC1-5 |
| NFR-NN-10 | Dynamic content, exam configs, plans, game settings | DATABASE §6, §8–10; ADR-0008 | F-29, F-42, F-58 | 4, 5, 8 | AC4-1, AC5-5 |
| NFR-NN-11 | No hardcoded annual exam rules | ADR-0008, EXAM_SOURCES | F-29 | 4 | AC4-1 grep test + review |
| NFR-NN-12 | No unmoderated messaging, targeted ads, gambling, manipulative monetization | CHILD_SAFETY §1, §4; GAMIFICATION §1 | F-35, F-41 | 5+ | AC5-4; design review |
| NFR-NN-13 | Privacy- and security-by-design | SECURITY, CHILD_SAFETY | all | all | SAC-1..22 |
| NFR-NN-14 | No provider keys/secrets in frontend | SECURITY T10, AI_POLICY §1 | F-44 | 1, 6 | AC6-4, gitleaks, bundle scan |
| NFR-NN-15 | No purchases/billable resources without approval | BUDGET.md | — | all | BUDGET §1–2 show approvals |
| NFR-NN-16 | No real student data in dev/test/demo | CHILD_SAFETY §7, TEST_STRATEGY §2 | — | all | Code review; factories only |
| NFR-NN-17 | No unverified compliance claims | SECURITY §6, CHILD_SAFETY header | — | all | Doc review (CROSS_REVIEW) |
| NFR-NN-18 | No fake implementations, integrations or test results | ADR-0007, TEST_STRATEGY §8 | — | all | Mock guard test; real CI logs |

## 2. Phase 0 tasks (master prompt §15)

| # | Task | Deliverable |
|---|---|---|
| 1 | PRD | [PRD.md](../PRD.md) |
| 2 | Technical specification | [TECHNICAL_SPEC.md](../TECHNICAL_SPEC.md) |
| 3 | MVP scope, P0–P3 | [FEATURE_INVENTORY.md](FEATURE_INVENTORY.md), PRD §4 |
| 4 | Modular architecture | [ARCHITECTURE.md](../ARCHITECTURE.md), [adr/](../adr/README.md) |
| 5 | Database schema & ER | [DATABASE.md](../DATABASE.md) |
| 6 | API contracts & authorization boundaries | [API_SPEC.md](../API_SPEC.md) |
| 7 | Bilingual content architecture | [CONTENT_LOCALIZATION.md](../CONTENT_LOCALIZATION.md) |
| 8 | Design system & mascot requirements | [DESIGN_SYSTEM.md](../DESIGN_SYSTEM.md) |
| 9 | AI architecture, speech alternatives, cost control | [AI_POLICY.md](../AI_POLICY.md) |
| 10 | Video & live architecture | [MEDIA_AND_LIVE.md](../MEDIA_AND_LIVE.md) |
| 11 | Fair ranking & gamification rules | [GAMIFICATION.md](../GAMIFICATION.md) |
| 12 | Child safety & privacy policy | [CHILD_SAFETY.md](../CHILD_SAFETY.md) |
| 13 | Threat model | [SECURITY.md](../SECURITY.md) §3 |
| 14 | Testing strategy | [TEST_STRATEGY.md](../TEST_STRATEGY.md) |
| 15 | Phased roadmap | [ROADMAP.md](../ROADMAP.md) |
| 16 | Acceptance criteria per phase | [ROADMAP.md](../ROADMAP.md) |
| 17 | Budget with zero authorized spending | [BUDGET.md](../../BUDGET.md) |
| 18 | CLAUDE.md | [CLAUDE.md](../../CLAUDE.md) |
| 19 | Cross-review | [CROSS_REVIEW.md](CROSS_REVIEW.md) |
| 20 | Phase 0 summary | [PHASE_0_REPORT.md](../PHASE_0_REPORT.md) |

## 3. Role requirements (master prompt §5)
| Requirement | Design reference | Verification |
|---|---|---|
| 8 roles, extensible | DATABASE §2 (`role`, `permission`, scoped `user_role`) | Seed + tests (Phase 1) |
| API + object-level enforcement | API_SPEC §2 | Authz matrix (TEST_STRATEGY §4) |
| Teachers limited to related students/content | API_SPEC §2 `teacher_can_view_student`, scoped roles | Matrix tests |
| Parents only linked children | `is_linked_parent`, SECURITY T13 | SAC-13 |
| Admin MFA + audit | FR-006, FR-261 | AC1-3, SAC-21 |
| Consent, recovery, sessions, lifecycle | PRD §4.1, CHILD_SAFETY §3, §6 | Phase 1/8 tests |

## 4. Owner design decisions (2026-12-12)
| Decision | Design reference | Phase | Verification |
|---|---|---|---|
| No imagery implying government affiliation; text language selectors | DESIGN_SYSTEM §10, PRD §3.1a | 1, 3 | AC1-10, AC3-6 |
| Subscriptions/payments only in parent portal | PRD FR-105, DESIGN_SYSTEM §10 | 5, 8 | AC5-6, AC8 tests |
| Rankings by U-Rating, safe pseudonyms | GAMIFICATION §7 | 5 | AC5-3 |
| No streaks, artificial urgency, promotional countdowns; timers only for exams/competitions | PRD FR-104, GAMIFICATION §4 | 4, 5, 11 | AC5-6 |
| Input border correction with verified states | DESIGN_PACKAGE_REVIEW §4.1 | 1 | AC1-10 |
| Adventure-game student identity; professional Studio/Parent | DESIGN_SYSTEM §0 | 1–5 | Design review at each phase |
| Asset provenance recorded; references not production assets | design/ASSET_PROVENANCE.md | 3+ | AC3-6 |
| Palette approved (OD-21) | DESIGN_SYSTEM §2 | 1 | AC1-10 |
| Hierarchy Subject → Course → Module → Topic → Lesson (OD-24) | PRD FR-020, DATABASE §4, UI_SCREENS 05 | 2 | AC2-1 |
| MVP subjects verified via OD-01 only (OD-25) | PRD FR-028, DATABASE §4 | 2, 4 | AC2-1, AC4-2 |
| No Library in MVP navigation (OD-28) | PRD §3.2, UI_SCREENS | 1–3 | Navigation review |
