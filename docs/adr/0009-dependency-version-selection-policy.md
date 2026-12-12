# ADR-0009: Dependency version selection policy

- Status: Accepted (Phase 1, 2026-12-12)
- Date: 2026-12-11, updated 2026-12-12

## Context
The owner asked to verify stable, mutually compatible versions and not just pick the newest.

## Decision
Select the LTS or latest minor that all companion packages declare support for; verify in a Phase 1 spike with CI; pin with hashes; update through bot PRs. Initial proposal: Python 3.13, Django 5.2 LTS, DRF 3.18, Nuxt 4 (spike 4.6 vs 4.7), Vue 3.5, TypeScript 5.9, Tailwind 4, PostgreSQL 17. See TECHNICAL_SPEC §1.

## Alternatives considered
- Django 6.1 (newest): drf-spectacular, channels and django-redis do not yet declare 6.1 support.
- TypeScript 7: major rewrite; tooling compatibility unverified.

## Consequences
We give up some newest features and gain stability. An upgrade to the next Django LTS is a planned roadmap item.

## Phase 1 result (2026-12-12): tested combination
Pinned in `backend/uv.lock` and `pnpm-lock.yaml`; all tests, type checks and the E2E journey pass with these versions.

| Component | Selected | Note |
|---|---|---|
| Python | 3.13 | |
| Django | 5.2.20 (LTS) | |
| Django REST Framework | 3.18.3 | |
| drf-spectacular | 0.30.0 | OpenAPI 3.1 |
| Celery | 5.7.0 | worker + beat run in the dev stack; outbox dispatch every 5 s |
| psycopg | 3.3.x (binary) | |
| django-redis | 7.0.0 | |
| PostgreSQL | 17 (`postgres:17-alpine`) | CI and Docker; the test suite also passes on 16 |
| Redis | 8 (`redis:8-alpine`) | dev only; licence review for production stays with OD-15 |
| Nuxt | **4.6.4** | 4.7.1 was two weeks old; re-evaluate in a dependency-update PR |
| Vue | 3.5.x | |
| TypeScript | 5.9.3 | TypeScript 7 not adopted |
| @nuxtjs/i18n | 10.8.0 | |
| Tailwind CSS | 4.3.x (Vite plugin) | |
| Pinia / @pinia/nuxt | 4.1.0 / 1.0.3 | peer-compatible |
| ESLint | 10.x with `@nuxt/eslint` 1.17 and `@intlify/eslint-plugin-vue-i18n` 4.5 | |
| Vitest / Playwright | 4.1.x / 1.66.x | |
| Auth libraries | none (django-allauth not adopted) | custom flows are small; TOTP via `pyotp`, secrets encrypted with `cryptography` Fernet |
