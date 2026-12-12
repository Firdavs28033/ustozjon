# ADR-0002: Domain events via a transactional outbox

- Status: Proposed
- Date: 2026-12-11

## Context
Modules must react to each other (lesson completed → XP; attempt graded → rating) without tight coupling, and rewards must never be duplicated or lost.

## Decision
Producers write an `outbox_event` row in the same DB transaction as the state change. A Celery task dispatches pending events to registered in-process consumers. Delivery is at-least-once; every consumer is idempotent using a unique constraint on its effect (e.g. `unique(source_type, source_id, rule_id)` on ledgers).

## Alternatives considered
- Direct function calls: simple but couples modules and mixes failures.
- Django signals: synchronous and not tied to commit.
- External broker (Kafka): unnecessary infrastructure.

## Consequences
Slight latency between action and reward (seconds). Requires outbox monitoring (lag metric, dead-letter after N retries).
