# Ustozjon

Bilingual (Uzbek Latin / Russian), child-safe, gamified educational platform for children preparing for admission
to Presidential Schools in Uzbekistan.

> Ustozjon is an independent educational product. It is not affiliated with any government body or school and does
> not guarantee admission.

## Status
**Phase 0 approved and merged (2026-12-12). Phase 1 (foundation) in progress since 2026-12-12** with the owner's
approval. Local development environment only; nothing is deployed and no money has been spent
(see [BUDGET.md](BUDGET.md)). Getting started: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

```bash
cp .env.example .env        # optional: override local-only defaults
docker compose up --build   # API :8000, student/parent app :3000, Studio :3001, Mailpit :8025
```

## Documentation
| Area | Document |
|---|---|
| Product requirements | [docs/PRD.md](docs/PRD.md) |
| Feature inventory & priorities | [docs/governance/FEATURE_INVENTORY.md](docs/governance/FEATURE_INVENTORY.md) |
| Technical specification | [docs/TECHNICAL_SPEC.md](docs/TECHNICAL_SPEC.md) |
| Architecture & ADRs | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/adr/](docs/adr/README.md) |
| Database | [docs/DATABASE.md](docs/DATABASE.md) |
| API | [docs/API_SPEC.md](docs/API_SPEC.md) |
| Bilingual content | [docs/CONTENT_LOCALIZATION.md](docs/CONTENT_LOCALIZATION.md) |
| Design system | [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md), [screens](docs/design/UI_SCREENS.md), [package review](docs/design/DESIGN_PACKAGE_REVIEW.md) |
| Gamification & ranking | [docs/GAMIFICATION.md](docs/GAMIFICATION.md) |
| AI Ustozjon | [docs/AI_POLICY.md](docs/AI_POLICY.md) |
| Video & live classes | [docs/MEDIA_AND_LIVE.md](docs/MEDIA_AND_LIVE.md) |
| Security & threat model | [docs/SECURITY.md](docs/SECURITY.md) |
| Child safety & privacy | [docs/CHILD_SAFETY.md](docs/CHILD_SAFETY.md) |
| Content policy | [docs/CONTENT_POLICY.md](docs/CONTENT_POLICY.md) |
| Testing | [docs/TEST_STRATEGY.md](docs/TEST_STRATEGY.md) |
| Roadmap & phase acceptance criteria | [docs/ROADMAP.md](docs/ROADMAP.md) |
| Deployment | [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) |
| Budget | [BUDGET.md](BUDGET.md) |
| Governance (traceability, risks, open decisions, exam sources, cross-review) | [docs/governance/](docs/governance/) |
| Phase 0 report | [docs/PHASE_0_REPORT.md](docs/PHASE_0_REPORT.md) |
| Local development | [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) |
| Engineering rules for contributors and AI agents | [CLAUDE.md](CLAUDE.md) |

## Stack (pinned in lock files, ADR-0009)
Python 3.13 · Django 5.2 LTS · Django REST Framework 3.18 · PostgreSQL 17 · Redis 8 · Celery 5.7 · Nuxt 4.6 · Vue 3.5 ·
TypeScript 5.9 · Tailwind CSS 4 · Docker Compose · GitHub Actions.

## Contributing
Read [CLAUDE.md](CLAUDE.md) first. Work on phase branches; never commit secrets or real personal data.
