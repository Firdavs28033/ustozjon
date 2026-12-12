# Ustozjon — Technical Specification

Status: Draft (Phase 0) · Version 0.1.0 · Labels as in [PRD](PRD.md).

## 1. Technology stack and version policy

### 1.1 Version policy [PROPOSED]
- Prefer **long-term-support** or the most recent minor release that **all** required companion packages declare
  support for. Do not choose a version only because it is the newest.
- Exact versions are pinned in lock files in Phase 1 (`uv.lock` / `requirements*.txt` with hashes; `pnpm-lock.yaml`).
- Dependency updates go through Renovate/Dependabot PRs with CI, never silent upgrades.

### 1.2 Candidate versions (checked 2026-12-11 against PyPI and npm registries)

| Component | Latest seen | **Proposed for Phase 1** | Reason |
|---|---|---|---|
| Python | 3.15.x | **3.13** | All candidate libs declare 3.13 support; 3.13 is mature. |
| Django | 6.1.4 | **5.2 LTS (5.2.x, latest 5.2.20)** | LTS with security support to April 2028. `drf-spectacular` 0.30, `channels` 4.3 and `django-redis` 7.0 declare Django 5.2/6.0 but **not 6.1**. Plan a move to the next LTS (6.2, expected 2027) as a dedicated task. |
| Django REST Framework | 3.18.3 | **3.18.x** | Declares Django 5.2–6.1. |
| drf-spectacular | 0.30.0 | **0.30.x** | OpenAPI 3 schema generation. |
| Django Channels | 4.3.2 | **4.3.x** (Phase 11 Arena; not installed earlier) | Only when real-time is needed. |
| Celery | 5.7.0 | **5.7.x** (verify Django 5.2 integration in Phase 1 spike) | Background jobs. |
| psycopg | 3.3.10 | **3.3.x** | PostgreSQL driver. |
| PostgreSQL | — | **17** [PROPOSED] | Mature; pgvector available. Version chosen at Phase 1 against available managed/local images. |
| pgvector (Python) / extension | 0.5.1 | Phase 6 only | Not installed before needed. |
| Redis | — | **7.x/8.x server or Valkey 8** [OPEN OD-15] | Licence differences must be reviewed before production. |
| django-allauth | 65.23.1 | **candidate** for parent auth + MFA | Decision in Phase 1 spike vs. custom + `django-otp`. |
| pytest / pytest-django | 9.2.0 / 4.14.0 | latest minor | Testing. |
| ruff / mypy | 0.17.7 / 2.4.1 | latest minor | Lint, types. |
| bandit / pip-audit | 1.9.4 / 2.10.1 | latest minor | Security CI. |
| Nuxt | 4.7.1 (released 2026-11-23) | **4.6.x or 4.7.x after a compatibility spike** | Avoid a two-week-old minor without verification. |
| Vue | 3.5.47 | **3.5.x** | — |
| TypeScript | 7.0.2 | **5.9.x** | TypeScript 7 is the native-port major; Nuxt/vue-tsc compatibility must be verified before adopting. |
| Tailwind CSS | 4.3.5 | **4.x** | — |
| @nuxtjs/i18n | 10.8.0 | **10.x** | — |
| Pinia / @pinia/nuxt | 4.1.0 / 1.0.3 | verify pairing in Phase 1 | — |
| Vitest / Playwright | 5.1.2 / 1.66.0 | latest minor | — |
| KaTeX | 0.19.1 | **0.19.x** | Math rendering. |
| Rive (`@rive-app/canvas`) / lottie-web | 2.59.0 / 5.13.0 | Decide in Phase 1 design spike [OPEN OD-09] | Mascot animation. |

> These are registry observations, not tested combinations. Phase 1 acceptance criteria require a working,
> CI-tested lock file before a version is considered "selected". Record final choices in ADR-0009.

## 2. Repository layout [PROPOSED]

```
ustozjon/
├── backend/                 # Django project (modular monolith)
│   ├── config/              # settings (base/dev/test/prod), urls, asgi/wsgi, celery
│   └── ustozjon/            # domain modules, one Django app each (see ARCHITECTURE §3)
├── frontend/                # Nuxt app: student + parent (one app, route groups)
├── studio/                  # Nuxt app: Ustozjon Studio (teachers/admins) — separate build & origin
├── packages/                # shared TS: API client (generated from OpenAPI), design tokens, i18n keys
├── infra/                   # docker compose, nginx, CI helpers
└── docs/
```
Two frontends keep the child bundle small and allow stricter CSP and a separate origin for staff (ADR-0006).

## 3. Non-functional requirements

| ID | Target | How verified |
|---|---|---|
| NFR-01 | 100k registered users; 1,000 concurrent active users load test | k6/Locust scenario in Phase 9 on a staging environment of documented size |
| NFR-02 | P95 < 500 ms ordinary endpoints (reads ≤ 50 items, simple writes) | Load test report; excludes AI, uploads, exports |
| NFR-03 | 99.9% availability objective | Uptime monitoring after launch; not claimed before |
| NFR-04 | Student first load ≤ 250 KB JS gzip; LCP ≤ 3 s on "Slow 4G" Lighthouse profile on mid/low Android | Lighthouse CI budget |
| NFR-05 | WCAG 2.2 AA contrast, focus, labels; reduced motion | axe-core in Playwright + manual review |
| NFR-06 | All UI strings localized | i18n key lint: no raw strings in templates; missing-key test |
| NFR-07 | Privacy-by-design, minimization, configurable retention | Deletion tests, retention jobs, CHILD_SAFETY review |
| NFR-08 | RPO ≤ 24 h, RTO ≤ 4 h at launch [PROPOSED] | Restore drill in Phase 9 |
| NFR-09 | Every list endpoint paginated (max page size 100) | API contract tests |

## 4. Cross-cutting conventions

### 4.1 API
- Base path `/api/v1/`. Breaking changes → `/api/v2/`. OpenAPI 3.1 generated by drf-spectacular is the contract;
  the TypeScript client is generated from it.
- Errors use RFC 9457 Problem Details (`application/problem+json`) with a stable `code` and localized `title`.
- Writes that create money/reward/attempt side effects accept an `Idempotency-Key` header.
- Cursor pagination for feeds/leaderboards; page-number pagination for Studio tables.
Details: [API_SPEC.md](API_SPEC.md).

### 4.2 Authentication [PROPOSED, see ADR-0005]
- Students and parents: **session cookie** (HttpOnly, Secure, SameSite=Lax) issued by Django, CSRF token for
  unsafe methods. The Nuxt app is served from the same site via Nginx so cookies work without exposing tokens to JS.
- Staff (Studio): separate session cookie name and path, mandatory TOTP MFA, shorter idle timeout (30 min).
- Parents (ADR-0012): passwordless `AuthChallenge` flows (Telegram one-click, Telegram code, e-mail code): random
  single-use challenge, 5-minute expiry, bound to the initiating browser session, atomic redemption, session key
  rotation. Multiple `AuthIdentity` rows per account (numeric Telegram id, e-mail, phone). Re-authentication for
  sensitive actions = password or a sign-in within the last 10 minutes. Telegram bot via `aiogram` (webhook with
  secret header, or polling); `MockTelegramProvider` in development, refused in production.
- Future Flutter app: short-lived access token + rotating refresh token (added in Phase 12).

### 4.3 Authorization
- Role → permission mapping stored in DB, cached in Redis, enforced by DRF permission classes **and**
  object-level policy functions in each module's `policies.py`. Default deny.

### 4.4 Feature flags
- `FeatureFlag(key, enabled, rollout_percent, roles[], allow_users[], deny_users[], description, owner)`.
- Evaluated server-side in a single `flags.is_enabled(key, actor)` service; API endpoints behind a flag return
  `404` (not `403`) when disabled so unfinished features are not discoverable.
- Frontend receives `GET /api/v1/me/flags` for display only.

### 4.5 Background jobs
- Celery with Redis broker. Every task is idempotent (natural key or `task_run` table), has a timeout, retry policy
  with backoff, and emits structured logs + metrics. No PII in task arguments (IDs only).

### 4.6 Caching
- Read-through caches with explicit keys per module; invalidation on publish events (`content.published`),
  not on TTL alone. Leaderboards in Redis sorted sets with periodic DB snapshots.

### 4.7 Observability [PROPOSED]
- JSON structured logs with request ID; PII scrubbing filter (phone, email, names, free text from children).
- Metrics via Prometheus format; error tracking via self-hosted or free tier (decision OD-16 — no spend).

## 5. Bilingual content
Summary here; full design in [CONTENT_LOCALIZATION.md](CONTENT_LOCALIZATION.md).
- UI strings: `@nuxtjs/i18n` JSON message files `uz` (default, Latin) and `ru`; backend messages via Django
  gettext. Locale stored on user profile; `Accept-Language` fallback.
- Content: base entity + `*_translation` rows per locale with their own workflow status.

## 6. Learning engine algorithms [PROPOSED]

### 6.1 Mastery model
Start with a transparent, explainable model rather than a black box:
- Each `Competency` has per-student `mastery ∈ [0,1]` and `evidence_count`.
- Update after each graded response with an Elo-style rule using item difficulty:
  `expected = 1 / (1 + 10^((d_item − θ_student)/400))`, `θ += K·(score − expected)`, mastery = logistic(θ).
  `K` decreases as evidence grows. Item difficulty is seeded by teachers and recalibrated offline.
- Mastered when mastery ≥ 0.8 **and** evidence_count ≥ 5 (thresholds configurable).
- Alternative considered: Bayesian Knowledge Tracing — more parameters to fit, harder to explain to parents. May be
  revisited with real (consented, anonymized) data in a later phase.

### 6.2 Next activity recommendation
Rule-based scoring over unlocked topics: prerequisite satisfaction, mastery gap, exam-template weight, recency,
spaced-revision due date. Deterministic and unit-testable; weights configurable.

### 6.3 Spaced revision
Simplified Leitner/SM-2 intervals (1, 3, 7, 14, 30 days) per competency, configurable.

### 6.4 Prerequisite graph
DAG validated on save with a topological sort (Kahn) inside the transaction; rejects cycles with a Problem
Details error listing the cycle path.

## 7. Data and privacy
- Data residency: see [SECURITY.md](SECURITY.md) §Regulatory and OD-07. Hosting location must be decided with
  legal advice before any real user data exists.
- All dev/test data is synthetic (factory_boy + Faker with `uz_UZ`/`ru_RU` where available).

## 8. Constraints
- No paid services in development. AI/speech/payment/storage use **clearly labelled mock adapters** (`MockLLMProvider`,
  `MockTTSProvider`, `MockPaymentProvider`, local MinIO) that are impossible to enable in production
  (startup check refuses mock providers when `ENVIRONMENT=production`).
