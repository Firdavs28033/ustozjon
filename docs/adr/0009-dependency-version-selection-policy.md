# ADR-0009: Dependency version selection policy

- Status: Proposed
- Date: 2026-12-11

## Context
The owner asked to verify stable, mutually compatible versions and not just pick the newest.

## Decision
Select the LTS or latest minor that all companion packages declare support for; verify in a Phase 1 spike with CI; pin with hashes; update through bot PRs. Initial proposal: Python 3.13, Django 5.2 LTS, DRF 3.18, Nuxt 4 (spike 4.6 vs 4.7), Vue 3.5, TypeScript 5.9, Tailwind 4, PostgreSQL 17. See TECHNICAL_SPEC §1.

## Alternatives considered
- Django 6.1 (newest): drf-spectacular, channels and django-redis do not yet declare 6.1 support.
- TypeScript 7: major rewrite; tooling compatibility unverified.

## Consequences
We give up some newest features and gain stability. An upgrade to the next Django LTS is a planned roadmap item.
