# Ustozjon — Architecture

Status: Draft (Phase 0) · Decisions recorded in [`adr/`](adr/README.md).

## 1. Architectural style [CONFIRMED by owner, justified in ADR-0001]
**API-first modular monolith**: one Django deployable, one PostgreSQL database, strong module boundaries.
No microservices, no Kubernetes at MVP. Modules that may be extracted later (AI, media, rankings, Arena, billing)
are designed with that in mind: they communicate through service interfaces and domain events, own their tables,
and never query other modules' tables directly.

## 2. System context

```mermaid
flowchart LR
  Student[Student browser / PWA] -->|HTTPS| Nginx
  Parent[Parent browser] -->|HTTPS| Nginx
  Staff[Teacher / Admin browser] -->|HTTPS, separate origin| Nginx
  Nginx --> NuxtApp[Nuxt student+parent app SSR]
  Nginx --> NuxtStudio[Nuxt Studio app]
  Nginx --> API[Django API /api/v1]
  API --> PG[(PostgreSQL)]
  API --> Redis[(Redis)]
  Worker[Celery workers] --> PG
  Worker --> Redis
  API --> S3[(S3-compatible storage)]
  Worker --> S3
  Worker -->|adapter| LLM[LLM provider - future, approval needed]
  Worker -->|adapter| Speech[TTS/STT provider - future]
  API -->|adapter| Pay[Click / Payme - future]
  Worker --> FFmpeg[FFmpeg transcoder]
```

## 3. Modules (Django apps)

| Module | Responsibility | Owns (main tables) | Publishes events | Extraction candidate |
|---|---|---|---|---|
| `core` | Shared kernel: base models, Problem Details errors, idempotency, pagination, audit helper | `idempotency_key`, `audit_event` | — | no |
| `identity` | Users, roles, permissions, sessions, MFA, parent-child links, consent; passwordless parent sign-in and the Telegram bot (`identity.telegram`, ADR-0012) | `user`, `role`, `parent_child_link`, `consent_record`, `student_profile`, `auth_identity`, `auth_challenge` | `user.registered`, `consent.withdrawn` | no |
| `geo` | Regions, districts | `region`, `district` | — | no |
| `platform` | Feature flags, settings, admin config | `feature_flag`, `app_setting` | `flag.changed` | no |
| `cms` | Subjects→courses→modules→topics→lessons, translations, workflow, versions, media references | `course…lesson_translation` | `content.published` | no |
| `media` | Uploads, scanning, transcoding, HLS, subtitles, signed URLs | `media_asset`, `transcode_job` | `media.ready` | **yes** |
| `assessment` | Question bank, versions, imports | `question*`, `import_batch` | `question.published` | no |
| `exams` | Exam templates per academic year, attempts, snapshots, grading | `exam_template`, `exam_attempt`, `attempt_answer` | `attempt.graded` | no |
| `learning` | Roadmaps, prerequisite graph, mastery, diagnostics, recommendations, mistake notebook, revision | `roadmap*`, `mastery_state`, `learning_event` | `mastery.changed`, `lesson.completed` | no |
| `gamification` | XP & U-Coin ledgers, achievements, missions, avatar items | `xp_ledger`, `coin_ledger`, `achievement*`, `mission*` | `reward.granted` | no |
| `ranking` | U-Rating, leagues, leaderboards, seasons, anti-cheat signals | `rating_state`, `rating_event`, `season`, `league` | `rating.changed` | **yes** |
| `games` | Game templates registry, game content configs, sessions | `game_template`, `game_config`, `game_session` | `game.completed` | no |
| `ai_tutor` | Conversations, RAG index, safety pipeline, quotas, provider adapters | `ai_conversation`, `ai_message`, `kb_chunk`, `ai_usage` | `ai.flagged` | **yes** |
| `arena` | Matches, matchmaking, real-time (Channels) — Phase 11 | `arena_match`, `arena_round` | `match.finished` | **yes** |
| `live` | Live class interfaces — Phase 12, disabled | `live_session`, `attendance` | — | **yes** |
| `parents` | Parent portal read models, parental controls, weekly summaries | `parental_control`, `summary` | — | no |
| `billing` | Plans, entitlements, subscriptions, payment adapters, webhook log | `plan`, `entitlement`, `subscription`, `payment_event` | `subscription.changed` | **yes** |
| `moderation` | Nickname/avatar review, reports, AI safety flags queue | `moderation_item` | `moderation.decided` | no |
| `notifications` | In-app notifications, future channels | `notification` | — | no |

### 3.1 Module rules
1. Each module exposes `services.py` (commands, transactional), `selectors.py` (queries), `policies.py`
   (authorization), `api/` (DRF views/serializers), `events.py`, `tasks.py`.
2. Cross-module calls go through the other module's `services`/`selectors` public functions only. Enforced by
   `import-linter` contracts in CI.
3. Foreign keys across modules are allowed to `identity.User` and to stable IDs; prefer IDs over ORM traversal
   across module boundaries.
4. Domain events: in-process event bus with a **transactional outbox** table (`core.outbox_event`) dispatched by
   Celery. This gives at-least-once delivery; consumers are idempotent. Moving a module out later means moving
   the consumer, not rewriting producers.

## 4. Key flows

### 4.1 Lesson completion → XP → mastery
```mermaid
sequenceDiagram
  participant S as Student app
  participant L as learning
  participant G as gamification
  participant R as ranking
  S->>L: POST /learning/activities/{id}/complete (Idempotency-Key)
  L->>L: validate unlock + record learning_event (tx)
  L->>L: write outbox(lesson.completed)
  L-->>S: 200 progress
  Note over L,G: Celery dispatches outbox
  L->>G: lesson.completed
  G->>G: insert xp_ledger with unique(source_type, source_id, rule_id)
```
XP is not rating; ranking only consumes `attempt.graded` from **rated** assessments.

### 4.2 Exam attempt
Start → server creates `exam_attempt` with immutable JSON snapshot of question versions + keys (keys never sent to
client) and `deadline_at`. Client autosaves answers; server rejects answers after `deadline_at` (+ small grace for
latency, configurable). Submit or deadline → Celery grades → `attempt.graded`.

### 4.3 Missing video fallback
Lesson availability selector returns only lesson variants whose type is enabled (flag) **and** has ready media
and published translation. A topic is completable through any configured required-activity set; teachers mark which
activities are required. A topic with only a video planned remains completable with its text/quiz alternative.

## 5. Video and live classes
See [MEDIA_AND_LIVE.md](MEDIA_AND_LIVE.md). Summary: `media` module with `StorageBackend` and `Transcoder`
interfaces; `live` module with `LiveProvider` interface and the `live_classes` flag off.

## 6. AI architecture
See [AI_POLICY.md](AI_POLICY.md). Summary: `ai_tutor` module behind `LLMProvider`, `EmbeddingProvider`,
`TTSProvider`, `STTProvider` interfaces; requests flow through a safety pipeline and quota service; RAG index
built only from published content; mock providers in development.

## 7. Deployment view (initial)
Single VM or small set of VMs with Docker Compose: `nginx`, `web` (gunicorn/uvicorn), `worker`, `beat`,
`postgres`, `redis`, optional `minio` in dev. Details and alternatives in [DEPLOYMENT.md](DEPLOYMENT.md).

## 8. Scaling path (documented, not built)
1. Vertical scaling + read caching + CDN for static/HLS.
2. Separate worker pools per queue (`default`, `media`, `ai`, `ranking`).
3. PostgreSQL read replica for analytics/leaderboard snapshots.
4. Extract `media` transcoding to dedicated workers/VM.
5. Extract `arena` real-time to its own ASGI service if concurrency requires.
Each step requires measurements showing need (ADR required).

## 9. Simplicity guardrails
Things we deliberately **do not** do at MVP: CQRS/event sourcing (ledgers are append-only tables, not a full event
store), GraphQL, service mesh, Kubernetes, multiple databases, custom ML training pipeline.
