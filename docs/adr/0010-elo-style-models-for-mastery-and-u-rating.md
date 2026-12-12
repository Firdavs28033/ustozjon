# ADR-0010: Elo-style models for mastery and U-Rating

- Status: Proposed
- Date: 2026-12-11

## Context
We need explainable mastery estimates and a fair knowledge rating without large training data.

## Decision
Use Elo-style updates with item difficulty for per-competency mastery (internal) and for U-Rating (public, only from rated comparable assessments). Parameters are configurable; items are recalibrated offline.

## Alternatives considered
- BKT/IRT: better with data, harder to explain and calibrate early.
- Points-based leaderboards: reward activity, not knowledge (violates requirements).

## Consequences
Cold-start inaccuracy; mitigated by provisional ratings hidden from public boards until enough rated items.
