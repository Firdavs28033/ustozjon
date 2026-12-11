# ADR-0008: Exam formats are data per academic year

- Status: Proposed
- Date: 2026-12-11

## Context
Presidential School exam rules change and must never be hardcoded (non-negotiable 11).

## Decision
`ExamTemplate` (academic year, sections, counts, difficulty mix, timing, scoring, stages, source URL, verification status) is created in Studio. Attempts snapshot the template. Code contains no exam-specific numbers.

## Alternatives considered
- Hardcoded config files per year: requires deploys and developers.

## Consequences
Template builder UI is more work in Phase 4; avoids yearly code changes.
