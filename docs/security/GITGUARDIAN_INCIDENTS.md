# GitGuardian incidents on PR #2 (Phase 1)

Status: both incidents are **false positives** (synthetic values used only in isolated test environments). The
literals have been removed from the current code. Git history was **not** rewritten (owner rule: no force-push
without explicit approval). GitGuardian was **not** disabled. The owner can resolve both incidents as
"false positive" in the GitGuardian dashboard; until then the GitGuardian check on PR #2 stays red because it scans
every commit of the PR. `main` has no required status checks (verified 2026-12-12 via the GitHub API).

| Incident | Detector | Where | Value was | Used for | Removed in |
|---|---|---|---|---|---|
| 43106447 | Generic Password | `.github/workflows/ci.yml`, commit `862b3df` | literal password of the CI PostgreSQL **service container** | the ephemeral database that GitHub Actions starts on `localhost` of a throwaway runner for one CI run; destroyed when the job ends | `ac27dd2` — now derived per run from `github.run_id`/`run_attempt` |
| 43106696 | Generic Password | `backend/ustozjon/identity/tests/test_invitations.py`, commit `ad7e4cb` | literal password typed into a unit test | creating a synthetic staff account inside the pytest test database (created and dropped per test run; test settings use a fast test-only hasher) | `73ddc3e` — generated at runtime with `secrets.token_urlsafe` |

### Incident 43108143 (2026-12-12, "Authentication Tuple")

Flagged line: `choices=[("LOGIN", "Login"), ("LINK", "Link")]` in
`backend/ustozjon/identity/migrations/0005_passwordless_auth.py` (commit `75fe5fa`). These are the database values
and labels of the `AuthChallenge.purpose` enum (ADR-0012), not a username/password pair; nothing authenticates with
them. **False positive.** The owner can mark it as such in the GitGuardian dashboard. No history rewrite.

## Verification that neither value was used outside isolated testing (2026-12-12)

- `git grep` over **every revision** of the repository (`git rev-list --all`): the first value appears only in
  `.github/workflows/ci.yml`; the second only in `backend/ustozjon/identity/tests/test_invitations.py`.
  Neither appears in `compose.yaml`, `.env.example`, Django settings, docs, seeds or any deployment file.
- No staging or production environment exists yet (Phase 1 is local development only), so no real system could have
  used either value. No external service accepts them.
- Nothing to revoke or rotate.

## Prevention

- Tests and CI must not contain credential-looking literals: generate them at runtime (`secrets.token_urlsafe`) or
  derive them per run. gitleaks (CI and local) and GitGuardian stay enabled.
