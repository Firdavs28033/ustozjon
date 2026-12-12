# ADR-0001: Use an API-first modular monolith

- Status: Proposed
- Date: 2026-12-11

## Context
The owner requires an API-first modular monolith. The team is small, the domain is still being discovered, and the initial load target (1,000 concurrent users) is well within one well-tuned Django deployment.

## Decision
Build one Django project with one Django app per domain module, one PostgreSQL database, and Celery workers. Enforce boundaries with `import-linter` contracts and module public interfaces (`services`, `selectors`, `policies`, `events`).

## Alternatives considered
- Microservices from day one: independent scaling and deployments, but distributed transactions, network failure modes, more infrastructure cost and operational load for a small team. Rejected as premature.
- Plain monolith without enforced boundaries: fastest start but extraction later becomes a rewrite. Rejected.

## Consequences
One deploy, one DB, simple transactions and local debugging. Risk: boundaries erode if not enforced; mitigated by CI contracts and code review. Extraction of AI, media, ranking, Arena or billing remains possible because they communicate through interfaces and events.
