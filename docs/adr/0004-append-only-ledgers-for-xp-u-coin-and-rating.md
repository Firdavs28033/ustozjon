# ADR-0004: Append-only ledgers for XP, U-Coin and rating

- Status: Proposed
- Date: 2026-12-11

## Context
Rewards and ratings are attractive targets for duplication bugs and manipulation; balances must be auditable.

## Decision
XP, U-Coin and rating changes are stored as append-only ledger rows with an idempotency key and a reason. Balances are materialized in a summary row updated in the same transaction. Corrections are compensating entries, never updates or deletes.

## Alternatives considered
- Mutable balance columns only: simple but unauditable and race-prone.
- Full event sourcing: unnecessary complexity.

## Consequences
Slightly more storage; straightforward audits and dispute handling.
