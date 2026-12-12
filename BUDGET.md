# Ustozjon — Budget

Status: Phase 0 · Policy: **no-spend by default**. Any expense requires the owner's explicit written approval,
recorded in §2 before it is incurred.

## 1. Approved budget
| Item | Amount | Approved by | Date |
|---|---|---|---|
| — | **0** | — | — |
**Total approved: 0 (zero).**

## 2. Actual spending
| Date | Item | Amount | Approval ref |
|---|---|---|---|
| — | — | **0** | — |
**Phase 1 (2026-12-12, in progress): 0 (zero).** Only free resources: Docker images and open-source packages,
GitHub Actions on a public repository (free). If the repository becomes private, GitHub's free monthly Actions minutes
apply; the owner will be told before any paid minutes could be used. Real SMS delivery is not connected (mock sink).

**Total actual: 0 (zero).** Phase 0 used only free resources: the owner's GitHub account (public repository created
by the owner), public web research and local tooling.

## 3. Pricing policy for estimates
Third-party prices are **not** invented. Each line below is filled from the provider's official pricing page at
decision time, with the URL and retrieval date. Until then values are marked `TBD (official quote needed)`.

## 4. Estimated monthly operating cost model
| Cost driver | Unit | Assumption variable | Unit price | Notes |
|---|---|---|---|---|
| App/worker compute | VM-month | `n_vm` (2–3 at launch) | TBD | Option A/B/C in DEPLOYMENT §3 |
| PostgreSQL | managed or VM | storage GB `db_gb` | TBD | Backups extra |
| Redis | managed or VM | — | TBD | — |
| Object storage | GB-month | `media_gb` | TBD | Images early; video from Phase 7 |
| Streaming egress / CDN | GB | `stream_gb = active × video_min × MB/min` | TBD | Low renditions reduce cost |
| Transcoding | CPU-min | `video_hours_uploaded` | TBD | Self-hosted FFmpeg = VM time |
| SMS OTP | message | `otp_per_month` | TBD | Local SMS gateways; abuse protection important |
| E-mail | message | — | TBD | Optional |
| LLM inference | tokens | see §5 | TBD | Phase 6 |
| TTS/STT | characters/minutes | see §6 | TBD | Phase 6/11 |
| Error tracking/monitoring | plan | — | 0 if self-hosted/free tier | OD-16 |
| Domain + TLS | year | — | TBD (TLS via Let's Encrypt = free) | — |
| Mascot/illustration design | one-off | — | TBD | Creative contract |
| Legal review | one-off | — | TBD | Required before production |
| Penetration test (external) | one-off | — | TBD | Optional, Phase 9 |

## 5. AI inference cost assumptions [PROPOSED variables]
- `A` = monthly active students using AI; `m` = messages per AI-active day (cap default 30); `d` = AI-active days/month;
  `t_in`, `t_out` = average tokens per message after context caps (estimate from Phase 6 measurements);
  `p_in`, `p_out` = official per-token prices.
- `AI_cost = A × m × d × (t_in × p_in + t_out × p_out) × (1 − cache_hit_rate)`.
- Controls: quotas, model routing, caching, pre-approved explanations, global monthly cap with auto-pause (AI_POLICY §5).

## 6. Speech processing cost assumptions
- TTS: `chars_per_reply × replies_spoken`; static lesson narration synthesized once and cached (one-off cost per lesson version).
- STT (opt-in, Phase 11): `minutes_of_audio`. Not retained.
- Open-source self-hosted alternative: GPU/CPU VM cost instead of per-unit price; quality must be benchmarked.

## 7. Storage and streaming assumptions
- Early phases: images only, small. Video (Phase 7): storage ≈ Σ(video hours × renditions × bitrate);
  egress ≈ viewers × minutes × rendition bitrate. Default to 360p for data-saver users.

## 8. Infrastructure alternatives
See DEPLOYMENT §3 (local DC VMs, international cloud managed services, hybrid) and AI_POLICY §4 (hosted vs
self-hosted models). Free/zero-cost choices are preferred in development: Docker locally, GitHub Actions free tier,
MinIO/mocks for providers.

## 9. Cost per active student
`cost_per_MAU = (fixed_infra + Σ variable_costs) / MAU`. Computed per scenario once unit prices are known.

## 10. Scaling scenarios (to be priced)
| Scenario | Registered | MAU | Concurrent peak | AI-active share | Video |
|---|---|---|---|---|---|
| S1 Closed beta | 500 | 300 | 50 | 50% | none |
| S2 Launch | 10,000 | 5,000 | 300 | 30% | limited |
| S3 Growth | 100,000 | 40,000 | 1,000 | 20% | full |
Shares are planning assumptions, not forecasts.

## 11. Decisions requiring spending approval
1. Any cloud/VM/staging environment (Phase 1 needs none; Phase 9 staging needs approval).
2. SMS gateway for real OTP (Phase 1 uses a local sink). Not needed for parent sign-in any more: Telegram and e-mail codes replace SMS (ADR-0012); `auth_sms` stays off.
3. Domain name.
4. LLM provider and monthly AI cap (Phase 6).
5. TTS/STT provider (Phase 6/11).
6. Object storage/CDN for media (Phase 7).
7. Payment provider merchant onboarding fees, if any (Phase 8).
8. Mascot/illustration design work.
9. Legal review.
10. External penetration test.
11. Paid GitHub features if the repository becomes private and CI minutes exceed the free allowance.

## Authentication revision (ADR-0012) — cost note

- Telegram Bot API: free. Creating a bot with @BotFather: free. Spent: $0.
- `aiogram` client: open source (MIT). Spent: $0.
- E-mail codes: Mailpit locally ($0). Production needs an SMTP / transactional e-mail provider; none chosen or paid
  for (decision open, must stay within approved budget).
