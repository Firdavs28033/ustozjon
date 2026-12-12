# Lighthouse performance check — Phase 1

Date: 2026-12-12. Tool: Lighthouse 13.8.0 (npm, free), Chromium 1243 headless. Target: the production Nuxt builds
served by the compose stack (`node .output/server/index.mjs`) on the developer machine.

Settings: Lighthouse **mobile** defaults — simulated slow 4G (150 ms RTT, ~1.6 Mbps), 4× CPU slowdown. Student app:
3 runs per page, medians below. Studio: 1 run, desktop preset.

## Budget (NFR-04)

- ≤ 250 KB JavaScript (gzip) on first load → **met: 101–104 KB** (brotli-compressed transfer).
- LCP ≤ 3 s on slow 4G → **met in simulation: ~0.76 s**.

## Results (medians)

| Page | Perf | A11y | Best pr. | SEO | LCP | TBT | CLS | JS transfer | Total transfer |
|---|---|---|---|---|---|---|---|---|---|
| `/` (uz) | 100 | 100 | 100 | 100 | 0.76 s | 24 ms | 0 | 103.5 KB | 169 KB |
| `/ru` | 100 | 100 | 100 | 100 | 0.76 s | 36 ms | 0 | 103.5 KB | 181 KB |
| `/login` | 100 | 100 | 100 | 100 | 0.76 s | 15 ms | 0 | 100.9 KB | 167 KB |
| `/child-login` | 100 | 100 | 100 | 100 | 0.76 s | 23 ms | 0 | 100.9 KB | 167 KB |
| Studio `/` (desktop) | 100 | 100 | 100 | — | 0.21 s | 0 ms | 0 | 97.8 KB | 159 KB |

## Fixes made because of this check

1. **Compression was off**: Nitro served JS uncompressed (entry chunk 299 KB on the wire, over budget). Enabled
   `nitro.compressPublicAssets` in both apps → brotli/gzip; entry chunk now 94 KB.
2. Pages without `<title>` / meta description (a11y 95, SEO 80) → app-wide default title and description from i18n;
   Studio additionally `noindex, nofollow`.

## Limitations (honest)

- Localhost run: network cost is simulated, not real; no CDN, TLS or real device.
- Authenticated pages (parent cabinet, privacy, notifications) were not measured; they reuse the same entry chunk.
- Remaining Lighthouse hints: unused JavaScript in the entry chunk, render-blocking CSS — no score impact today.
- Must be repeated on a real low-end Android phone before closed beta (planned March 2027).

## Reproduce

```bash
docker compose up -d --build --wait
npx lighthouse@13 http://localhost:3000/ --only-categories=performance,accessibility,best-practices,seo \
  --chrome-flags="--headless=new" --output=json --output-path=./lh-home.json
```
