# OD-29 — Object storage evaluation

Date: 2026-12-12 (Phase 2). Status: **recommendation, awaiting owner confirmation** (OD-29 is a "light" decision).
Budget impact: **$0** — nothing is provisioned by this evaluation.

## 1. What Ustozjon needs to store

| Phase | Objects | Volume (MVP estimate) | Notes |
|---|---|---|---|
| 2 | Lesson images uploaded in Studio (re-encoded) | hundreds–low thousands, < 1 GB | private; served only through the API after authorization |
| 4 | Bulk-import files (CSV/XLSX) | small | short retention |
| 6 | Optional TTS audio cache | small–medium | regenerable |
| 7 | Recorded video (source + HLS renditions), subtitles | tens–hundreds of GB | needs signed URLs, range requests, lifecycle rules |
| 8 | Data exports (encrypted; currently in PostgreSQL) | small, 7-day TTL | could move to storage later |

Requirements: private by default; no public buckets; server-side authorization before any download; S3 API for the
later video pipeline; works on a developer laptop and in CI for free; reversible.

## 2. Candidates

Facts below were checked on 2026-12-12 from project pages and recent independent comparisons (sources in §6).
Items marked **UNVERIFIED** could not be confirmed from a primary source in this session (the GitHub API for
third-party repositories and several vendor sites were not reachable from the build sandbox).

| Option | Licence | Maintenance status | S3 compatibility | Resources | Ops complexity | Cost |
|---|---|---|---|---|---|---|
| **Local filesystem adapter** (Django `FileSystemStorage`, private directory) | BSD (Django) | Part of Django 5.2 LTS | none needed (not S3) | none | none | $0 |
| **SeaweedFS** | Apache-2.0 | Active, long-running project with frequent releases | Good for common operations (put/get/multipart, presigned URLs); some advanced features partial | Low; single `weed server -s3` binary/container | Low for one node; moderate for multi-node (master/volume/filer) | $0 self-hosted |
| **Garage** (Deuxfleurs) | AGPL-3.0 | Active (2.x line in 2026, NLnet-funded work) | Core API good; **no bucket versioning, object lock or full bucket policies/ACLs** (by design) | Very low; built for small geo-distributed clusters | Low; simple cluster layout commands | $0 self-hosted; AGPL needs a licence note if we ever modify it |
| **RustFS** | Apache-2.0 | Young, fast-moving project positioned as a MinIO replacement; maturity for production **UNVERIFIED** | Aims at MinIO-level compatibility | Low–moderate | Low | $0 self-hosted |
| **Ceph RGW** | LGPL-2.1/3 | Mature, enterprise-grade | Very good | High (needs several nodes, RAM) | High | $0 software, high ops cost |
| **Versity S3 Gateway**, **Zenko CloudServer** | Apache-2.0 | Active, niche | Good (gateway to a filesystem / backends) | Low | Moderate | $0 |
| **MinIO** | AGPL-3.0 | Community edition archived/maintenance mode; community images withdrawn in 2025–2026 | Reference S3 | Low | Low | Not acceptable: no maintained free build |
| **Managed S3-compatible storage** (later, OD-07) | Commercial service | Provider-dependent | Native | none on our side | Lowest | **Paid** — needs budget approval and a data-localisation/legal review (SECURITY §6) |

## 3. Assessment

- **Security.** The decisive controls are ours, not the store's: private storage, random object keys (no user input in
  paths), content validation and re-encoding before storage, and every download behind an API permission check.
  All candidates can be kept private. Garage's missing bucket policies do not matter because buckets are never public.
- **Reversibility.** Django's `STORAGES` setting abstracts the backend. Code only uses the storage API
  (`save/open/delete/exists`), never filesystem paths or S3 calls, so switching from filesystem to any S3 store is a
  configuration change plus a one-off copy of objects (`rclone` or a management command).
- **Operational load for a two-person team.** Local filesystem is zero-ops and fully sufficient for Phase 2 (images
  only, single server, local development). An S3 server is only needed once video (Phase 7) or multiple app servers
  exist.
- **Licensing.** Apache-2.0 options (SeaweedFS, RustFS) carry no copyleft obligations. Garage's AGPL-3.0 is fine for
  running an unmodified server but adds a licence-review step.

## 4. Recommendation

1. **Phase 2 (now): local filesystem adapter behind Django `STORAGES["media"]`.** Files live in a private directory
   (`MEDIA_PRIVATE_ROOT`, a Docker volume in the dev stack) that no web server serves directly; the API streams
   files after authorization. Implemented in this phase for Studio images. No new container, no cost.
2. **When S3 is needed (Phase 7 video, or a multi-server staging environment): SeaweedFS** as the self-hosted
   S3-compatible store, via `django-storages` (`S3Storage`). Reasons: Apache-2.0, long track record, small single
   container for dev/CI, scales to multi-node later. **Garage** is the fallback if a very small footprint or
   multi-site replication matters more than versioning/object lock. **RustFS**: re-evaluate in Phase 7; promising
   but young.
3. **Production (Phase 10): decide with OD-07** between self-hosted SeaweedFS on the chosen host and a managed
   S3-compatible service in a jurisdiction that satisfies personal-data localisation. Any paid option requires
   explicit budget approval (BUDGET.md).
4. **Do not use MinIO** community images (archived, no security updates).

## 5. What was implemented

- `STORAGES["media"]` = `FileSystemStorage(location=MEDIA_PRIVATE_ROOT)` with no `base_url`: there is no public
  media URL. Override with `MEDIA_STORAGE_BACKEND` (e.g. `storages.backends.s3.S3Storage`) when an S3 store is
  approved; `django-storages` is not installed until then.
- `cms` media service writes only re-encoded images under random keys (`cms/images/<uuid>.<ext>`) and reads them
  back through authorized endpoints (see `docs/API_SPEC.md` §Studio).

## 6. Sources (retrieved 2026-12-12)

- Garage project: https://garagehq.deuxfleurs.fr/ and NLnet project pages https://nlnet.nl/project/Garage/
- LWN coverage of self-hosted S3 after MinIO: https://lwn.net/Articles/1077739/ , https://lwn.net/Articles/1079611/
- InfoQ, "MinIO S3 API alternatives" (Dec 2025): https://www.infoq.com/news/2025/12/minio-s3-api-alternatives
- Comparisons (secondary sources): https://blog.elest.io/rustfs-vs-seaweedfs-vs-garage-which-minio-alternative-should-you-pick/ ,
  https://rilavek.com/resources/self-hosted-s3-compatible-object-storage-2026 ,
  https://www.gigenet.com/blog/minio-alternatives/ , https://lowcloud.io/en/blog/minio-alternatives
- SeaweedFS testing notes (Feb 2026): https://simonwillison.net/2026/Feb/13/seaweedfs-testing/
