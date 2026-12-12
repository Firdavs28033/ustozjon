# ADR-0006: Separate Nuxt applications for students/parents and for Studio

- Status: Proposed
- Date: 2026-12-11

## Context
The children's app must be light and playful; staff tools are heavy (editors, tables) and need stricter security boundaries.

## Decision
Two Nuxt apps sharing a `packages/` workspace (API client, tokens, i18n utilities). Studio on its own subdomain/origin with its own CSP and cookie.

## Alternatives considered
- One app with route-level code splitting: shared origin means shared cookies/CSP and risk of shipping editor code to children.

## Consequences
Two builds to maintain; mitigated by the shared workspace.
