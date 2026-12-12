# Feature Inventory and MVP Priorities

Status: Draft (Phase 0). Priorities are **[PROPOSED]** until the owner approves them.

Priority scale (same as PRD §4): **P0** MVP closed beta · **P1** public launch · **P2** post-launch · **P3** future.
"Phase" = the roadmap phase where the feature is built (see [`../ROADMAP.md`](../ROADMAP.md)).
"Flag" = the feature flag key that gates it while unfinished.

| ID | Feature | Priority | Phase | Flag | FR refs |
|---|---|---|---|---|---|
| F-01 | uz/ru UI localization, Uzbek Latin default | P0 | 1 | — | NFR-06 |
| F-02 | Parent registration and login | P0 | 1 | — | FR-001, FR-010 |
| F-03 | Child profiles created by parent; child login | P0 | 1 | — | FR-002, FR-003 |
| F-04 | Versioned parental consent | P0 | 1 | — | FR-004 |
| F-05 | Role + object-level permissions | P0 | 1 | — | FR-005, §5 roles |
| F-06 | Staff MFA and invitation-only staff accounts | P0 | 1 | — | FR-006 |
| F-07 | Audit log | P0 | 1 | — | FR-261 |
| F-08 | Server-enforced feature flags | P0 | 1 | — | FR-260, FR-262 |
| F-09 | Region/district configuration | P0 | 1 | — | FR-007 |
| F-10 | Session management, token rotation | P0 | 1 | — | FR-008 |
| F-11 | Account export and deletion workflow | P0 | 1 (base), 8 (UI) | — | FR-009, FR-222 |
| F-12 | Course hierarchy CMS (Ustozjon Studio) | P0 | 2 | `studio` | FR-020, FR-026, FR-028 |
| F-13 | Lesson types TEXT, QUIZ, INTERACTIVE | P0 | 2 | — | FR-021, FR-201 |
| F-14 | Content translation with per-locale approval | P0 | 2 | — | FR-023 |
| F-15 | Publication workflow + version history | P0 | 2 | — | FR-022, FR-024 |
| F-16 | KaTeX math rendering | P0 | 2 | — | FR-025 |
| F-17 | Media library (images) | P1 | 2 | `media_library` | FR-027 |
| F-18 | Prerequisite graph with cycle prevention | P0 | 3 | — | FR-040 |
| F-19 | Versioned roadmaps preserving progress | P0 | 3 | — | FR-041 |
| F-20 | Diagnostic assessment | P0 | 3 | — | FR-042 |
| F-21 | Personalized next-activity recommendation | P0 | 3 | — | FR-043, FR-047 |
| F-22 | Mastery tracking | P0 | 3 | — | FR-044 |
| F-23 | Adventure-map roadmap UI | P0 | 3 | — | FR-046 |
| F-24 | Spaced revision | P1 | 3 | `spaced_revision` | FR-045 |
| F-25 | Core question types (6) | P0 | 4 | — | FR-060, FR-061 |
| F-26 | Image-based questions | P1 | 4 | `q_image` | FR-060 |
| F-27 | Audio and interactive questions | P2 | 11 | `q_audio`, `q_interactive` | FR-060 |
| F-28 | Bulk question import with preview | P1 | 4 | `bulk_import` | FR-062 |
| F-29 | Exam templates per academic year with source verification | P0 | 4 | — | FR-063, FR-064 |
| F-30 | Mock exam attempts with server timing and snapshots | P0 | 4 | `mock_exams` | FR-065, FR-066 |
| F-31 | Result analysis | P0 | 4 | — | FR-067 |
| F-32 | Mistake notebook | P0 | 4 | — | FR-068 |
| F-33 | Progress history (student/parent) | P0 | 3–4 | — | FR-080, FR-081 |
| F-34 | XP ledger | P0 | 5 | — | FR-100, FR-104 |
| F-35 | U-Coin ledger and cosmetic shop | P1 | 5 | `ucoin` | FR-101 |
| F-36 | Achievements, daily missions, quests | P1 | 5 | `missions` | FR-102 |
| F-37 | Avatar customization (pre-approved assets) | P1 | 5 | `avatar` | FR-103 |
| F-38 | U-Rating and leagues | P1 | 5 | `rating` | FR-120, FR-122, FR-124 |
| F-39 | National/regional/district/subject/seasonal boards | P1 | 5 | `leaderboards` | FR-121 |
| F-40 | Friend and group boards | P2 | 11 | `friend_boards` | FR-121 |
| F-41 | Nickname/avatar moderation queue | P0 | 5 | — | FR-123 |
| F-42 | Game framework + 4 MVP templates | P1 | 5 | `games` | FR-160 |
| F-43 | Additional game templates | P2 | 11 | per template | FR-161 |
| F-44 | AI text tutor with RAG over approved content | P1 | 6 | `ai_tutor` | FR-180 |
| F-45 | Deterministic math verification | P1 | 6 | — | FR-181 |
| F-46 | TTS + basic animated avatar | P1 | 6 | `ai_voice` | FR-182 |
| F-47 | STT, lip-sync, whiteboard actions | P2 | 11 | `ai_stt`, `ai_whiteboard` | FR-183 |
| F-48 | Image question understanding | P3 | 12+ | `ai_vision` | FR-184 |
| F-49 | AI parental controls and cost caps | P1 | 6 | — | FR-185 |
| F-50 | AI safety pipeline | P1 | 6 | — | FR-186 |
| F-51 | AI-assisted content drafting in Studio | P2 | 11 | `ai_authoring` | FR-187 |
| F-52 | Video upload, HLS transcoding, signed playback, subtitles | P1 | 7 | `video` | FR-200 |
| F-53 | Live classroom | P3 | 12 | `live_classes` (off) | FR-202 |
| F-54 | Parent dashboard (children, progress, results) | P0 | 8 | — | FR-220, FR-105 |
| F-55 | Parental controls (time limit, AI, ranking visibility) | P0 | 8 | — | FR-221 |
| F-56 | Consent and data request management UI | P0 | 8 | — | FR-222 |
| F-57 | Weekly parent summary (in-app) | P1 | 8 | `weekly_summary` | FR-082 |
| F-58 | Plans, entitlements, quotas | P1 | 8 | `billing` | FR-240, FR-223, FR-243 |
| F-59 | Click / Payme adapters (real integration needs approval) | P1 | 8 | `payments_live` (off) | FR-241, FR-242 |
| F-60 | Arena 1v1, friend, AI practice | P2 | 11 | `arena` | FR-140, FR-142 |
| F-61 | Arena team matches and tournaments | P3 | 12 | `arena_tournaments` | FR-141 |
| F-62 | Teacher content analytics | P2 | 11 | `teacher_analytics` | FR-083 |
| F-63 | Support console (least-privilege) | P1 | 9 | — | roles §5 |
| F-64 | Low-bandwidth/PWA offline caching of text lessons | P2 | 11 | `offline` | NFR-04 |
| F-65 | Flutter mobile apps | P3 | 12 | — | — |
| F-66 | In-app notifications (no private messaging) | P1 | 8 | `notifications` | — |

## Totals

| Priority | Count | Feature IDs |
|---|---|---|
| **P0** | 33 | F-01–F-16, F-18–F-23, F-25, F-29–F-34, F-41, F-54–F-56 |
| **P1** | 21 | F-17, F-24, F-26, F-28, F-35–F-39, F-42, F-44–F-46, F-49, F-50, F-52, F-57–F-59, F-63, F-66 |
| **P2** | 8 | F-27, F-40, F-43, F-47, F-51, F-60, F-62, F-64 |
| **P3** | 4 | F-48, F-53, F-61, F-65 |
| **Total** | **66** | |

The table above is the source of truth. If a priority changes, update this table, the totals and
[`TRACEABILITY.md`](TRACEABILITY.md) in the same commit. Totals were counted by parsing the table on 2026-12-11.

### Note on F-45 (math verification)
F-45 is P1 because it ships with the AI tutor, but the deterministic checker it relies on is also used by
numeric question grading in Phase 4 (P0). The grading part is covered by F-25.
