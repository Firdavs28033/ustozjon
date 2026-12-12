# Ustozjon

Bilingual (Uzbek Latin / Russian), child-safe, gamified educational platform for children preparing for admission
to Presidential Schools in Uzbekistan.

> Ustozjon is an independent educational product. It is not affiliated with any government body or school and does
> not guarantee admission.

## Status
**Phase 0 — Discovery, architecture and documentation: approved by the owner (2026-12-12).** Phase 1 has not started and needs separate approval. There is no application code yet. Nothing is deployed,
and no money has been spent (see [BUDGET.md](BUDGET.md)).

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
| Engineering rules for contributors and AI agents | [CLAUDE.md](CLAUDE.md) |

## Planned stack
Python · Django 5.2 LTS · Django REST Framework · PostgreSQL · Redis · Celery · Nuxt 4 · Vue 3 · TypeScript ·
Tailwind CSS · Docker Compose · GitHub Actions. Final versions are pinned in Phase 1 (ADR-0009).

## Contributing
Read [CLAUDE.md](CLAUDE.md) first. Work on phase branches; never commit secrets or real personal data.
