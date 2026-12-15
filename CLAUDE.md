# Ustozjon — Engineering Rules

## Project identity
Ustozjon is a bilingual (Uzbek Latin default, Russian), child-safe educational platform for Presidential School
preparation in Uzbekistan. It is an independent product: never imply government affiliation or guaranteed admission.

## Current phase
**Phases 0 and 1 approved and merged (2026-12-12). Phase 2 (Studio & Course CMS) in progress** on PR #3
(owner's conditional approval 2026-12-12; local development environment only). Phase 3 needs separate explicit
approval. Check `docs/ROADMAP.md` and `CHANGELOG.md`
for the active phase before any task. Do not start the next phase without the owner's explicit approval.

## Permanent rules
- Follow the approved PRD (`docs/PRD.md`) and architecture (`docs/ARCHITECTURE.md`, `docs/adr/`).
- Communicate with the project owner in Uzbek. Use English for code, identifiers, comments, technical docs and commits.
- Support Uzbek and Russian localization. No user-facing literal strings in code.
- Never hardcode educational content or yearly exam rules (exam formats are `ExamTemplate` data per academic year).
- Teachers manage content through Ustozjon Studio.
- Missing videos must not block learning.
- Live lessons remain disabled until approved.
- Enforce feature flags on both frontend and backend; the backend is authoritative (disabled endpoints return 404).
- Use a modular monolith unless a documented requirement justifies another architecture (ADR required).
- Preserve child privacy and safety (`docs/CHILD_SAFETY.md`).
- Never use real child data in tests, fixtures, seeds or demos.
- Never expose AI provider or any other credentials; secrets never reach the frontend or git.
- Do not publish unreviewed AI-generated educational content.
- Never fabricate working functionality or test results. Mocks are named `Mock*`, visibly labelled, and refused in production.
- Validate business rules on the server.
- Make reward, ranking and payment operations idempotent (ledgers + unique constraints + Idempotency-Key).
- Require authorization checks (permission + object policy) for every protected resource; default deny.
- Run relevant tests before declaring completion.
- Document assumptions and unresolved risks (`docs/governance/`).
- Never spend money without explicit approval (`BUDGET.md`).
- Never force-push or merge without explicit approval. Never change repository visibility or branch protection.
- Do not start the next development phase without explicit approval.
- Update documentation when implementation changes.
- Prefer maintainable solutions over unnecessary complexity.

## Before every task
1. Inspect git status.
2. Read relevant project documentation.
3. Verify the active phase.
4. Identify affected modules.
5. Review security and child safety implications.
6. Define acceptance criteria.

## After every task
1. Run relevant tests.
2. Run relevant security checks.
3. Review the diff.
4. Update documentation.
5. Report changed files.
6. Report test results (actual output only).
7. Report remaining risks and blockers.
8. Report any actual expenditure.
9. Stop at the approved scope boundary.

## Engineering conventions (from Phase 1)
- Backend: Python 3.13, Django 5.2 LTS, DRF, Celery, PostgreSQL, Redis (versions per ADR-0009, pinned in lock files).
- Module layout per Django app: `services.py`, `selectors.py`, `policies.py`, `events.py`, `tasks.py`, `api/`.
  Cross-module access only through public services/selectors (import-linter enforced).
- Domain events via transactional outbox (ADR-0002); consumers idempotent.
- API: `/api/v1/`, OpenAPI via drf-spectacular, RFC 9457 errors, paginated lists, public UUID IDs.
- Frontend: Nuxt 4, Vue 3, TypeScript strict, Tailwind, Pinia, @nuxtjs/i18n; no `v-html`; KaTeX with `trust: false`.
- Tests: pytest, Vitest, Playwright; authorization matrix for every endpoint.
- Commits: small, focused, Conventional Commits style, English. Branch per phase: `phase-N/<topic>`.

## Key documents
`docs/PRD.md`, `docs/TECHNICAL_SPEC.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/API_SPEC.md`,
`docs/SECURITY.md`, `docs/CHILD_SAFETY.md`, `docs/AI_POLICY.md`, `docs/ROADMAP.md`, `BUDGET.md`,
`docs/governance/OPEN_DECISIONS.md`, `docs/governance/RISK_REGISTER.md`.
