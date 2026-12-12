# Content-Security-Policy for the web apps

Status: implemented in Phase 2 (closes auth review finding F-03). Applies to the student/parent app (`frontend/`)
and Ustozjon Studio (`studio/`). The Django API keeps its own stricter policy (`default-src 'none'`).

## 1. Policy

Built by `packages/web-security/src/csp.ts` and applied by `server/plugins/csp.ts` in each Nuxt app, with a fresh
random nonce (144 bits) for every server-rendered response:

```
default-src 'self';
script-src 'self' 'nonce-<random>';
script-src-attr 'none';
style-src 'self' 'unsafe-inline';
img-src 'self' data: blob:;
font-src 'self' data:;
connect-src 'self' [NUXT_CSP_CONNECT_SRC origins];
media-src 'self' blob:;
worker-src 'self';
manifest-src 'self';
object-src 'none';
frame-src 'none';
frame-ancestors 'none';
base-uri 'none';
form-action 'self'
[; upgrade-insecure-requests]   (NUXT_CSP_UPGRADE_INSECURE_REQUESTS=true behind HTTPS)
[; report-uri <url>]            (NUXT_CSP_REPORT_URI, optional)
```

## 2. Decisions

| Decision | Why |
|---|---|
| Nonce, not hashes, for scripts | Nuxt's SSR output has per-request inline scripts (`window.__NUXT__` config, import map) whose content changes with runtime config; hashes would need a rebuild per change. The nonce is added to every `<script>` and `<link rel="modulepreload">` in the `render:html` hook. |
| `'self'` for script files, no `'strict-dynamic'` | All JS chunks are served from the app's own origin (`/_nuxt/`). Without `'strict-dynamic'` a script added by other code still needs to be same-origin. |
| No `'unsafe-eval'` | Vue templates are precompiled; vue-i18n messages are precompiled by `@nuxtjs/i18n`; KaTeX does not evaluate code. Verified by the Playwright tests (zero violations). |
| `'unsafe-inline'` for styles only | KaTeX renders `style="…"` attributes for formula layout and Vue `:style` bindings render inline styles during SSR. CSS cannot execute script; exfiltration via CSS is limited by `img-src`/`font-src`/`connect-src 'self'`. Revisit with `style-src-attr` once all target browsers support it. |
| `data:` for images and fonts | Vite inlines small assets (< 4 KB) as `data:` URLs; the original SVG mascot (OD-09) may use inline SVG data. `data:` is not allowed for scripts. |
| `blob:` for images and media | Image previews before upload in Studio; future recorded video/audio players (Phase 7). |
| `worker-src 'self'` | Lottie Light (OD-09, later) runs on the main thread and needs no workers or eval; a same-origin worker stays possible. |
| No Trusted Types yet | Vue's runtime inserts static template content via `innerHTML`; enforcing `require-trusted-types-for 'script'` needs a Vue policy. Tracked as a later hardening item. |
| Production builds only | The Vite dev server injects inline scripts and uses websockets for hot reload. The Docker/CI stack runs production builds, so E2E always runs under the policy. |

## 3. Verification

- Unit (`packages/web-security/src/csp.test.ts`): no `unsafe-eval`, no wildcards or foreign hosts, nonce format
  (header-injection guard), `connect-src` accepts only `https:`/`wss:` origins, nonce added to every script tag,
  idempotent.
- E2E (`frontend/tests/e2e/csp.spec.ts`), run in CI against the Docker stack: both apps, uz and ru pages hydrate with
  **zero** `securitypolicyviolation` events; every response gets a new nonce; an injected inline `<script>` and an
  inline `onerror` handler are blocked; client-side language switching works under the policy.
- Lesson pages with KaTeX formulas are covered by the content E2E tests (Phase 2 Studio/CMS) under the same check.

## 4. Operations

Override per environment (server-side runtime config, never shipped to the browser):
`NUXT_CSP_CONNECT_SRC` (comma-separated `https://`/`wss://` origins), `NUXT_CSP_UPGRADE_INSECURE_REQUESTS`,
`NUXT_CSP_REPORT_URI`. Do not add third-party script hosts; a new requirement needs a security review and an update
of this document.
