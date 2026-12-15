# Phase 2 report — Ustozjon Studio and Course CMS

Date: 2026-12-15. Branch `claude/project-thread-171f9c`, PR #3 (not merged; awaiting the owner's review).
Budget: **$0 spent** (only free, open-source tools; no paid AI, video, SMS, payment or hosting services).

## 1. Scope delivered

| Owner brief item | Result |
|---|---|
| Early hardening: web CSP (F-03) | Done. Nonce-based CSP for both apps, no `unsafe-eval`, Playwright regression tests (`security/CSP.md`). |
| Early hardening: export encryption (F-05) | Done. AES-256-GCM, HKDF keys from `DATA_EXPORT_KEYS` (outside repo and DB), AAD binding, rotation/expiry/deletion documented (SECURITY.md §9), 18 tests. |
| OD-29 object storage | Evaluated (`research/OBJECT_STORAGE_EVALUATION.md`). Implemented the reversible private local-filesystem adapter; SeaweedFS recommended when S3 is needed. **Needs owner confirmation.** |
| Studio (professional teacher dashboard) | Done: dashboard, structure tree, lesson editor, review queue, history — bilingual, mobile + desktop. Not Django admin. |
| Hierarchy, ordering, prerequisites | Subject → Course → Module → Topic → Lesson (OD-24), up/down + drag and drop, prerequisites with cycle check. |
| Lesson types | Registry of all 8 types. **Only TEXT is implemented.** Others can exist only as placeholders, are never shown to students and never block learning. AI_SESSION and LIVE stay disabled. |
| Workflow | Draft → In review → Approved → Published → Archived per translation; role permissions; reviewer ≠ author; immutable published revisions; rollback; append-only journal + audit; AI-assisted flag shown to reviewers. |
| Teacher experience | Secure rich text (TipTap, whitelist), KaTeX formulas with live preview, images with alt text, callouts, side-by-side translation with OUTDATED warning, student-style preview, status badges, empty states, unsaved-changes guard, design tokens (OD-21). |
| Student side | Course list, course outline, lesson reader in the selected language; a lesson missing in that language is labelled and opened in the other language only on the student's choice. |

## 2. The 15-step acceptance workflow

Automated in `frontend/tests/e2e/cms-workflow.spec.ts`, run in **Uzbek and Russian**, against the local stack:

1. Head teacher signs in with password + TOTP (MFA). 2–5. Creates subject, course, module, topic and publishes them.
6. Uzbek text lesson with formula and image. 7. Russian translation beside the source. 8. Preview of both languages
(KaTeX rendered). 9. Submit both; the author has no Approve button. 10. A content editor approves (has no Publish
button); the head teacher publishes. 11. A student opens the course and reads the lesson in the selected language.
12. Draft lessons are hidden (also 404 by id). 13. A planned VIDEO lesson does not appear and does not block the topic.
14. Forged publish / structure requests from the content editor return 403. 15. History shows created → submit →
approve → publish. Every Studio and student page in the journey is checked for **zero CSP violations** and **no
serious/critical axe (WCAG 2.1 AA) violations**.

ROADMAP AC2-1…AC2-6: AC2-1 (E2E), AC2-2 (workflow tests + E2E), AC2-3 (OUTDATED tests), AC2-4 (student API tests),
AC2-5 (30-payload XSS corpus for validator and renderer + CSP tests), AC2-6 (upload tests: type sniffing, size,
pixel bomb, re-encode, EXIF/polyglot) — all covered by passing tests.

## 3. Test results (actual, local, 2026-12-15)

| Check | Result |
|---|---|
| Backend pytest | 369 passed (59 in `cms`), incl. authorization matrix for every new endpoint |
| ruff, ruff format, mypy (105 files), import-linter (8 contracts), bandit, `makemigrations --check` | clean |
| Web lint + typecheck (all packages) | clean |
| Vitest | design-tokens 25, web-security 9, content-renderer 15, studio 6, frontend 6 — all passed |
| Playwright (whole suite, 1 worker) | 19 passed (incl. CMS uz + ru, CSP, sign-in and parent-child journeys, encrypted export download) |
| gitleaks 8.28.0 (git range + working tree) | no leaks |
| `pnpm audit --audit-level high` | passes; 6 **moderate** advisories in dev tooling (`glob`, `minimatch`, transitive) |
| Semgrep | runs in CI only (registry blocked locally) |
| Performance (student, cold cache, local) | course list 105 KB JS, lesson with formulas 168 KB JS (KaTeX lazy-loaded) — budget ≤ 250 KB |

CI status for the final commit is reported in the PR.

## 4. Bugs found by the E2E/i18n checks and fixed

- Studio components in `components/cms/` were not resolved (Nuxt path prefix): forms silently did not open.
- Switching the language tab could run a workflow action on the previous language (stale translation) — now the
  current translation is cleared on switch and stale responses are dropped.
- Inserting an image right after a block formula replaced the formula.
- Several referenced translation keys were missing; the i18n unit test now fails on any missing key.
- The web app lacked the new CMS/export error messages.

## 5. Decisions and points for the owner

- **OD-29:** confirm "local filesystem adapter now, SeaweedFS later, no MinIO".
- **OD-24 order:** implemented Subject → Course → Module → Topic → Lesson as approved; the Phase 2 brief listed
  "courses, subjects" in the other order — treated as a list, not a new order.
- **Reviewer ≠ author (R-31):** the head teacher's own lessons need a second staff member to approve before
  publishing. A single-person exception would be a new decision.
- **Structure labels** are stored as validated JSON per node (no separate translation tables, no review for labels);
  documented in DATABASE.md §4.
- **QUIZ / INTERACTIVE** were listed for Phase 2 in ROADMAP but need the question bank (Phase 4) and game templates
  (Phase 5); they stay placeholders (R-29).

## 6. Limitations (honest)

- Only TEXT lessons; no video/audio/document players (Phase 7), no AI (Phase 6), no live lessons (Phase 12).
- Prerequisites are stored and validated but not enforced for students until Phase 3 (R-32).
- Roles are global; no per-subject scoping of teachers yet.
- UI strings and E2E sample texts are AI-drafted; native review needed (R-22, R-30).
- Local measurements only (no real device, no CDN); real Telegram still untested (R-28).
- Screenshots are in the project files (`ustozjon/phase-2/`), not in the public repository.
