# Test Strategy and Coverage Plan

Status: Draft (Phase 0). No application code exists yet, so **no tests have been run**. This document defines what
each phase must test and report. Test results are reported only from real runs (non-negotiable 18).

## 1. Test pyramid
| Level | Tool | Scope | Runs |
|---|---|---|---|
| Unit | pytest, Vitest | Domain services, policies, algorithms (mastery, Elo, DAG), validators, renderers | Every push |
| Integration | pytest + PostgreSQL + Redis (Docker) | API endpoints, transactions, outbox, Celery tasks (eager + real worker smoke) | Every push |
| Contract | OpenAPI diff, schema tests | Breaking changes, no PII fields on public schemas | Every PR |
| Authorization | pytest parametrized matrix | Every endpoint × every role + anonymous + other-owner | Every PR |
| Component | Vitest + Vue Test Utils | UI components, i18n keys, accessibility attributes | Every push |
| E2E | Playwright | Critical journeys in uz and ru, mobile viewport | PR (smoke), nightly (full) |
| Accessibility | axe-core in Playwright, manual screen-reader checks | Key pages | PR + release |
| Performance | Lighthouse CI, k6 or Locust | Budgets, API P95 | Nightly / Phase 9 |
| Security | bandit, semgrep, pip-audit, npm audit/osv, gitleaks, ZAP baseline | See SECURITY §4 | PR / nightly / Phase 9 |
| AI evaluation | Offline eval harness | Safety red-team set, grounding, uz/ru quality, math verification | Phase 6+, before provider change |

## 2. Test data
- factory_boy / fishery factories; Faker locales; obviously fictional names (e.g. "Test Bola 01").
- A synthetic "seed world": 2 subjects, 3 courses, 50 lessons, 300 questions, 1 exam template marked
  `UNVERIFIED — SAMPLE`, 200 synthetic students across 3 regions.
- **Never** real child or parent data.

## 3. Critical journeys (E2E)
1. Parent registers → consents → creates child → child logs in (uz and ru).
2. Child takes diagnostic → roadmap shows unlocked topics → completes text lesson + quiz → XP awarded once.
3. Teacher drafts lesson (uz) → editor translates (ru) → head teacher approves/publishes → child sees it; ru child
   does not see uz-only lesson.
4. Mock exam: start → autosave → disconnect/resume → deadline enforced → result + mistakes notebook.
5. Parent sees progress, sets AI off, hides child from leaderboard → leaderboard no longer shows child.
6. Feature flag off → endpoint 404, UI entry hidden.
7. Staff without MFA cannot access Studio.

## 4. Authorization test matrix
For every endpoint a test declares expected status codes for: anonymous, STUDENT(self), STUDENT(other), PARENT(linked),
PARENT(unlinked), TEACHER(scope), TEACHER(out of scope), CONTENT_EDITOR, HEAD_TEACHER, MODERATOR, SUPPORT, SUPER_ADMIN.
A CI check fails if a URL pattern has no matrix entry.

## 5. Special test classes
- **Idempotency & concurrency**: N parallel identical requests (threads/processes against real PostgreSQL) produce
  exactly one ledger row/one attempt submission.
- **Exam timing**: server clock controlled (freezegun / time-machine); answers after deadline rejected.
- **Roadmap versioning**: publishing v2 with mapping preserves mastery and completion.
- **DAG**: cycles of length 1..n rejected with the cycle path.
- **Translation workflow**: outdated detection, self-review forbidden.
- **Localization**: catalogs have identical keys; no raw strings (lint); RTL not needed.
- **Deletion**: all `pii=True` fields erased/anonymized.
- **Mock provider guard**: app refuses to start with `Mock*` providers when `ENVIRONMENT=production`.
- **Webhooks** (Phase 8): invalid signature, replay, amount mismatch rejected.

## 6. Coverage plan
| Area | Line coverage target | Branch/critical target |
|---|---|---|
| Domain services & policies (backend) | ≥ 90% | 100% of policy functions have allow + deny tests |
| Ledgers, grading, rating, billing | ≥ 95% | All idempotency paths tested |
| API views/serializers | ≥ 80% | Authz matrix 100% of endpoints |
| Frontend components | ≥ 70% | Question renderers and math rendering 90% |
| E2E | — | 7 critical journeys green in both locales |
Coverage is a guide, not a goal: untested critical rules block release even with high overall coverage.

## 7. Performance test conditions (NFR-02 definition)
Staging environment size documented in the report; dataset = synthetic 100k users, 10k questions; scenario mix:
70% reads (roadmap, lesson, leaderboard), 25% writes (answers, completions), 5% exam start/submit; ramp to 1,000
virtual concurrent active users; P95 measured per endpoint group, excluding AI/uploads/exports.
Results reported with raw output; targets are never declared met without a run.

## 8. Reporting format (every phase)
Commands executed, environment, pass/fail counts, coverage numbers, skipped tests with reasons, links to CI runs.
