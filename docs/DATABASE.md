# Ustozjon — Database Design

Status: Draft (Phase 0). PostgreSQL 17 [PROPOSED]. This is the **initial logical schema**; Django models in each
phase implement the relevant part and may refine names. Changes to this document must accompany migrations.

## 1. Conventions
- Primary keys: `bigint` identity internally; public API exposes **UUIDv7** `public_id` columns for objects that
  appear in URLs (prevents enumeration/IDOR guessing; not a substitute for authorization).
- All tables: `created_at`, `updated_at` (`timestamptz`). Soft delete only where business-required (`archived_at`).
- Money: `numeric(14,2)` + `currency char(3)`; never floats.
- Enums: PostgreSQL `text` + `CHECK` constraint (Django `TextChoices`) — easier migrations than native enums.
- Ownership: every table belongs to exactly one module (prefix in comments, Django app label in code).
- Append-only tables (ledgers, audit, payment events, attempt snapshots): DB role used by the app has no
  `UPDATE`/`DELETE` grants on them in production [PROPOSED, Phase 9 hardening]; also enforced by model `save()` guard.
- Personal data columns are tagged in model metadata (`pii=True`) to drive export/deletion and log scrubbing.

## 2. Identity, consent and geography

```mermaid
erDiagram
  USER ||--o| STUDENT_PROFILE : has
  USER ||--o| PARENT_PROFILE : has
  USER ||--o{ USER_ROLE : has
  ROLE ||--o{ USER_ROLE : grants
  ROLE ||--o{ ROLE_PERMISSION : includes
  PARENT_PROFILE ||--o{ PARENT_CHILD_LINK : manages
  STUDENT_PROFILE ||--o{ PARENT_CHILD_LINK : linked
  PARENT_PROFILE ||--o{ CONSENT_RECORD : gives
  STUDENT_PROFILE ||--o{ CONSENT_RECORD : about
  CONSENT_DOCUMENT ||--o{ CONSENT_RECORD : version
  REGION ||--o{ DISTRICT : contains
  DISTRICT ||--o{ STUDENT_PROFILE : located
  USER ||--o{ USER_SESSION : has
  USER ||--o{ MFA_DEVICE : has
```

| Table | Key columns | Constraints / notes |
|---|---|---|
| `user` | id, public_id, kind (`STUDENT`,`PARENT`,`STAFF`), phone_e164 (nullable), email (nullable), username (students), password_hash, preferred_locale, is_active, last_login_at | unique(phone_e164), unique(lower(email)), unique(username); students have no phone/email |
| `role` | code (`SUPER_ADMIN`…`STUDENT`), name_key | seeded; extensible |
| `permission` | code (e.g. `cms.lesson.publish`) | seeded from code |
| `role_permission`, `user_role` | — | `user_role` may be scoped: `scope_type` (`GLOBAL`,`COURSE`,`SUBJECT`), `scope_id` |
| `student_profile` | user_id, display_name (pseudonym, moderated), first_name (optional, private, pii), avatar_config_json, birth_year (not full DOB), grade, district_id, ranking_visibility (`PUBLIC_PSEUDONYM`,`HIDDEN`) | display_name unique per platform; moderation status |
| `parent_profile` | user_id, full_name (pii), verified_phone_at | — |
| `parent_child_link` | parent_id, student_id, relation, status (`ACTIVE`,`PENDING_INVITE`,`REVOKED`), created_via (`CREATED_CHILD`,`GUARDIAN_INVITE`) | unique(parent_id, student_id); invite requires token + primary parent approval |
| `consent_document` | code, version, locale, body_md, effective_at | immutable |
| `consent_record` | parent_id, student_id, document_id, granted_at, withdrawn_at, ip_hash, user_agent_hash | append-only |
| `region`, `district` | code, name_uz, name_ru, sort | data, not code: 14 regions + 209 districts loaded by `load_districts` from `geo/data/districts.json` (**UNVERIFIED** against SOATO, R-25) |
| `user_session` | session_key_hash, user_id, device_label, created_at, last_seen_at, revoked_at | — |
| `mfa_device` | user_id, type (`TOTP`), secret_encrypted, confirmed_at | secret encrypted at rest (app-level key) |
| `auth_identity` | public_id, user_id, provider (`TELEGRAM`/`EMAIL`/`PHONE`/`GOOGLE`), subject_hash, subject_encrypted, verified_at, last_used_at | unique (provider, subject_hash) and (user, provider); subject = numeric Telegram id / e-mail / phone (ADR-0012) |
| `auth_challenge` | public_id, kind, purpose (`LOGIN`/`LINK`), status, token_hash, binding_hash, subject_hash, subject_encrypted, code_hash, attempts, code_sent_at, expires_at, consumed_at, initiated_by_id, locale, device_label | single use, 5-minute expiry, bound to the browser session |
| `guardian_invite` (change) | channel (`EMAIL`/`PHONE`), recipient_hash (was phone_hash) | e-mail by default (ADR-0012) |

## 3. Platform
| Table | Key columns |
|---|---|
| `feature_flag` | key unique, enabled, rollout_percent, roles text[], allow_user_ids bigint[], description, owner |
| `app_setting` | key unique, value_json, schema_json, updated_by |
| `audit_event` | actor_id, actor_role, action, object_type, object_id, ip_hash, request_id, diff_json (PII-redacted), created_at — append-only (partitioning later if volume requires) |
| `outbox_event` | id, topic, payload_json (IDs only), status, attempts, available_at, dispatched_at |
| `idempotency_key` | key, actor_id, endpoint, request_hash, response_json, created_at — unique(actor_id, endpoint, key), TTL cleanup |

## 4. CMS (content)

```mermaid
erDiagram
  SUBJECT ||--o{ COURSE : has
  COURSE ||--o{ MODULE : has
  MODULE ||--o{ TOPIC : has
  TOPIC ||--o{ LESSON : has
  LESSON ||--o{ LESSON_VERSION : versions
  LESSON_VERSION ||--o{ LESSON_TRANSLATION : translations
  LESSON_VERSION }o--o{ MEDIA_ASSET : uses
  TOPIC }o--o{ COMPETENCY : teaches
  COURSE ||--o{ COURSE_TRANSLATION : translations
```

| Table | Key columns | Notes |
|---|---|---|
| `subject` | code, sort, is_exam_subject, exam_spec_ref, enabled | translations in `subject_translation`; root of the confirmed hierarchy Subject → Course → Module → Topic → Lesson (OD-24); MVP enables only subjects verified in the official spec via OD-01 (OD-25) |
| `course` | subject_id, code, status, target_grade | `course_translation(locale, title, description, status)` |
| `module` / `topic` | parent_id, sort, code | translations per locale |
| `competency` | code, subject_id, parent_id | skill taxonomy used by mastery and questions |
| `lesson` | topic_id, type (registry code), required_for_completion bool, sort, current_published_version_id | — |
| `lesson_version` | lesson_id, version_no, frozen, created_by, content_schema_version | unique(lesson_id, version_no) |
| `lesson_translation` | lesson_version_id, locale, title, body_json, status, source_locale, source_hash, author_id, reviewer_id, approved_at, published_at | unique(lesson_version_id, locale); reviewer ≠ author (check in service) |
| `lesson_type` | code (`TEXT`,`QUIZ`,`INTERACTIVE`,`VIDEO`,`AI_SESSION`,`AUDIO`,`DOCUMENT`,`LIVE`), enabled_flag_key | registry; type enablement via flags |
| `workflow_transition` | object_type, object_id, from_status, to_status, actor_id, comment | append-only |

**As implemented in Phase 2** (`backend/ustozjon/cms/`, migration `cms.0001_initial`; deviations from the plan above):
- Structure labels (subject/course/module/topic) are a validated `translations` JSON column
  `{uz: {title, description}, ru: {…}}` instead of separate `*_translation` tables: they are short labels without a
  review workflow, and the per-locale review applies to lesson text only. Structure nodes have `status`
  (DRAFT/PUBLISHED/ARCHIVED), `sort`, `published_at`, `archived_at`.
- `topic_prerequisite(topic, requires)` unique, no self-reference, same course, cycle-checked in the service.
- `lesson_type` is a code registry (`cms/lesson_types.py`), not a table; flags gate delivery.
- `lesson_translation` also stores `lesson_id` (denormalized) for the partial unique constraint *one PUBLISHED row
  per (lesson, locale)*, plus `content_hash`, `source_hash` (OUTDATED detection), `edit_revision` (optimistic lock),
  `ai_assisted`, `last_edited_by`, `publisher`, `review_comment`. Once published, only status/archive fields may
  change (model guard + tests); new edits create a new `lesson_version`.
- `workflow_transition` is append-only and keyed by lesson/locale/version; `media_asset` stores private storage
  keys, sha256, dimensions and uploader; lesson translations reference assets through an M2M table.

## 5. Media
| Table | Key columns |
|---|---|
| `media_asset` | public_id, kind (`IMAGE`,`VIDEO`,`AUDIO`,`DOCUMENT`,`SUBTITLE`), storage_key, mime, size, sha256, status (`UPLOADED`,`SCANNING`,`PROCESSING`,`READY`,`FAILED`,`REJECTED`), locale (nullable), uploaded_by |
| `media_rendition` | asset_id, profile (`hls_360p`,`hls_720p`, …), manifest_key, duration_s |
| `transcode_job` | asset_id, status, attempts, error, started_at, finished_at |
| `playback_progress` | student_id, asset_id, position_s, completed — unique(student_id, asset_id) |

## 6. Assessment and exams

```mermaid
erDiagram
  QUESTION ||--o{ QUESTION_VERSION : versions
  QUESTION_VERSION ||--o{ QUESTION_TRANSLATION : translations
  QUESTION_VERSION }o--o{ COMPETENCY : measures
  EXAM_TEMPLATE ||--o{ EXAM_SECTION : has
  EXAM_SECTION ||--o{ SECTION_RULE : selects
  EXAM_TEMPLATE ||--o{ EXAM_ATTEMPT : instantiated
  EXAM_ATTEMPT ||--o{ ATTEMPT_ANSWER : has
  STUDENT_PROFILE ||--o{ EXAM_ATTEMPT : takes
```

| Table | Key columns | Notes |
|---|---|---|
| `question` | public_id, subject_id, type, created_by | — |
| `question_version` | question_id, version_no, answer_key_json, scoring_json, difficulty (Elo scale), status, frozen | answer key never serialized to student APIs |
| `question_translation` | question_version_id, locale, stem_json, options_json, explanation_json, hints_json, accepted_text_answers[], status, source_hash | — |
| `import_batch` | uploaded_by, file_asset_id, status (`VALIDATING`,`PREVIEW`,`COMMITTED`,`FAILED`), report_json | — |
| `exam_template` | code, academic_year (e.g. `2026/2027`), title per locale, status, source_url, source_retrieved_at, verification_status, verified_by, version_no, frozen | **no exam rules in code** |
| `exam_section` | template_id, sort, subject_id, duration_s (nullable), stage_no | — |
| `section_rule` | section_id, competency_id/tag, difficulty_band, count, points_each, negative_points | selection rules for question pools |
| `exam_attempt` | public_id, student_id, template_version_id, mode (`PRACTICE`,`MOCK`,`RATED`), started_at, deadline_at, submitted_at, status, snapshot_json (frozen question version IDs + keys), score_json | snapshot immutable after insert |
| `attempt_answer` | attempt_id, slot_no, answer_json, answered_at, time_spent_ms, is_correct, points | unique(attempt_id, slot_no); rejected after deadline |

## 7. Learning
| Table | Key columns | Notes |
|---|---|---|
| `roadmap` | course_id, status | — |
| `roadmap_version` | roadmap_id, version_no, frozen, published_at | — |
| `roadmap_node` | roadmap_version_id, topic_id, world_key, position_json | — |
| `roadmap_edge` | roadmap_version_id, from_node_id, to_node_id | DAG validated in service (cycle check) |
| `roadmap_migration` | from_version_id, to_version_id, mapping_json | explicit mapping for progress preservation |
| `student_roadmap` | student_id, roadmap_version_id, started_at | unique(student_id, roadmap_id) |
| `mastery_state` | student_id, competency_id, theta, mastery, evidence_count, next_review_at | unique(student_id, competency_id); keyed on stable competency IDs, so survives roadmap versions |
| `learning_event` | student_id, kind, object_type, object_id, payload_json, occurred_at | append-only |
| `mistake_entry` | student_id, question_version_id, attempt_answer_id, status (`OPEN`,`RESOLVED`), resolved_at | — |
| `diagnostic_session` | student_id, template_id, status, result_json | — |

## 8. Gamification and ranking
| Table | Key columns | Notes |
|---|---|---|
| `xp_ledger` | student_id, amount (>0 except compensations), reason_code, source_type, source_id, rule_id, created_at | **unique(student_id, source_type, source_id, rule_id)** — idempotency |
| `xp_balance` | student_id PK, total, level | updated in same tx |
| `coin_ledger` | student_id, amount (±), reason_code, source_type, source_id, idempotency_key | unique(student_id, idempotency_key); balance ≥ 0 enforced in service with row lock |
| `coin_balance` | student_id PK, balance | CHECK balance ≥ 0 |
| `cosmetic_item` | code, slot, price_coins, asset_id, active | **no real-money price column** |
| `student_item` | student_id, item_id, acquired_at | unique(student_id, item_id) |
| `achievement`, `student_achievement` | rule_json; unique(student_id, achievement_id) | — |
| `mission`, `student_mission` | period (`DAILY`,`WEEKLY`), rule_json, reward; unique(student_id, mission_id, period_start) | — |
| `season` | code, starts_at, ends_at, status | — |
| `league` | code (`BRONZE`…`ELITE`), min_rating, sort, season_id | thresholds as data |
| `rating_state` | student_id, subject_id (nullable = overall), rating, rated_items, provisional bool, season_id | unique(student_id, subject_id, season_id) |
| `rating_event` | student_id, attempt_id, delta, before, after, algorithm_version | unique(student_id, attempt_id) |
| `leaderboard_snapshot` | scope (`NATIONAL`,`REGION`,`DISTRICT`,`SUBJECT`), scope_id, season_id, taken_at, rows_json (pseudonyms only) | — |
| `integrity_signal` | student_id, kind, score, details_json, reviewed_by, decision | anti-cheat review queue |

## 9. Games, AI, Arena, Live
| Table | Key columns |
|---|---|
| `game_template` | code (`MENTAL_ARITHMETIC`, …), config_schema_json, enabled_flag_key |
| `game_config` | template_id, topic_id, config_json (validated against schema), status, translations |
| `game_session` | student_id, config_id, started_at, finished_at, score, result_json |
| `ai_conversation` | student_id, started_at, locale, lesson_context_id, retention_until |
| `ai_message` | conversation_id, role (`student`,`assistant`,`system_note`), content (redacted), safety_flags_json, tokens_in, tokens_out, provider, model |
| `ai_usage_daily` | student_id, date, messages, tokens, tts_seconds — unique(student_id, date) |
| `kb_chunk` | source_type, source_version_id, locale, text, embedding vector(N) (pgvector, Phase 6) |
| `arena_match`, `arena_participant`, `arena_round` | Phase 11; immutable after finish |
| `live_session`, `live_attendance` | Phase 12; flag `live_classes` off |

## 10. Parents, billing, moderation, notifications
| Table | Key columns |
|---|---|
| `parental_control` | student_id PK, daily_minutes_limit, ai_enabled, ai_daily_messages, voice_enabled, ranking_visibility |
| `plan` | code, name translations, price numeric, currency, period, active — **prices entered only after owner approval** |
| `entitlement` | plan_id, feature_key, quota_json |
| `subscription` | parent_id, plan_id, status, current_period_start/end, provider, provider_ref |
| `payment_event` | provider, provider_event_id, type, amount, currency, raw_payload_redacted, signature_valid, received_at — **unique(provider, provider_event_id)**, append-only |
| `moderation_item` | kind (`NICKNAME`,`AVATAR`,`AI_FLAG`,`REPORT`), object_ref, status, decided_by, reason |
| `notification` | public_id, recipient_id, kind, params (JSON, no PII beyond the child's pseudonym), dedupe_key, read_at — **unique(recipient, kind, dedupe_key)** (idempotent event consumers) |
| `data_request` | public_id, requested_by (parent), kind (`EXPORT`,`DELETE`), subject (`ACCOUNT`,`CHILD`), student_id, status (`PENDING`,`READY`,`SCHEDULED`,`COMPLETED`,`CANCELLED`,`EXPIRED`), scheduled_for, expires_at, export_json (cleared on expiry) |
| `guardian_invite` | student_id, invited_by, phone_hash, token_hash (keyed), status, expires_at, accepted_by — implemented in Phase 1 |
| `staff_invite` | email (pii), role, token_hash (keyed), status, expires_at, invited_by, accepted_user — implemented in Phase 1 |

## 11. Indexing and performance notes
- Composite indexes on (`student_id`, `created_at`) for ledgers/events; partial indexes for `status = 'PUBLISHED'`.
- `learning_event`, `audit_event`: designed so that monthly range partitioning can be added when measured volume justifies it (not expected before launch); start with plain tables + indexes.
- Leaderboards read from Redis sorted sets; `leaderboard_snapshot` is the durable copy.
- `pgvector` HNSW index on `kb_chunk.embedding` (Phase 6), only for published content.

## 12. Migration policy
- Expand → migrate → contract for breaking changes; no destructive migration without backup and owner approval
  in production.
- Data migrations are idempotent and tested on a synthetic dataset.

## 13. Retention (summary; authoritative in CHILD_SAFETY.md)
`ai_message` content: 30 days default then deleted/aggregated [PROPOSED]; raw audio/images: not stored by default;
`audit_event`: 1 year [PROPOSED]; deleted accounts: anonymized within 30 days, backups roll off per backup policy.
