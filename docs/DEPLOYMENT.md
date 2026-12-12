# Deployment Plan

Status: Draft (Phase 0). **Nothing is deployed and no infrastructure exists.** Provisioning any billable resource
requires explicit owner approval recorded in [BUDGET.md](../BUDGET.md).

## 1. Environments
| Env | Purpose | Where | Data |
|---|---|---|---|
| `local` | Development | Developer machine, Docker Compose | Synthetic seed only |
| `ci` | Automated tests | GitHub Actions runners (free tier minutes for public repo; verify limits if private) | Synthetic |
| `staging` | Integration, beta rehearsal, load tests | **Not provisioned** — needs approval | Synthetic |
| `production` | Live users | **Not provisioned** — needs approval, legal review of hosting location (OD-07) | Real |

## 2. Local stack (Phase 1)
`docker compose` services: `nginx`, `api` (Django, gunicorn/uvicorn), `worker` (Celery), `beat`, `postgres:17`,
`redis`, `minio` (dev only, labelled), `mailsink` (dev only). Frontends run with Nuxt dev servers or behind nginx
for same-site cookie testing. `.env.example` documents every variable without real values.

## 3. Production topology options [PROPOSED; decision OD-07]
| Option | Description | Pros | Cons |
|---|---|---|---|
| A. Local Uzbek data center / cloud VMs + Docker Compose | 2–3 VMs (app, db, worker), managed backups if offered | Simplest legal position on data location; low latency for users | Fewer managed services; more ops work; provider maturity to assess |
| B. International cloud region + managed PostgreSQL/Redis/S3 | Managed services | Mature tooling, managed backups | Cross-border transfer questions (legal review), latency, cost in USD |
| C. Hybrid | Personal data DB in Uzbekistan; CDN/HLS/static abroad | Balances legal and performance | More complex networking |
Recommendation: decide after legal advice (SECURITY §6). Architecture works on any of them (S3-compatible storage, plain Docker).

## 4. Release process
- Trunk-based with phase branches; `main` protected (owner decides protection rules — we do not change them).
- CI builds images tagged by commit SHA; staging deploy on merge (after staging exists); production deploy is
  manual approval.
- Migrations: expand/contract; backup before migration; no destructive migration in production without approval.
- Zero-downtime target via rolling restart behind nginx; maintenance page as fallback.

## 5. Secrets
- Never in git (gitleaks enforced). Production secrets in the host's secret store or an encrypted file managed
  outside the repo (e.g. SOPS + age) [PROPOSED]; separate keys per environment; rotation runbook.

## 6. Backups and recovery
- PostgreSQL: daily base backup + WAL archiving (PITR), encrypted, stored off-host in a different location;
  retention 30 days [PROPOSED]. Object storage: versioning for content assets.
- Quarterly restore drill; RPO ≤ 24 h, RTO ≤ 4 h at launch [PROPOSED], tightened later.

## 7. Observability
Health endpoints (`/healthz`, `/readyz`), structured logs, metrics (Prometheus-compatible), uptime checks,
error tracking (self-hosted or free tier — OD-16). Alerting on error rate, latency, queue depth, outbox lag, AI spend.

## 8. CDN and media
Static assets and HLS segments through a CDN only after cost approval; signed URLs for private media.
