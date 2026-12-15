import tailwindcss from '@tailwindcss/vite'

// Ustozjon Studio (staff). Separate app and origin (ADR-0006). Talks to the Django API on the same site (session cookie, CSRF header).
export default defineNuxtConfig({
  compatibilityDate: '2026-11-01',
  devtools: { enabled: false },
  ssr: true,
  modules: ['@nuxtjs/i18n', '@pinia/nuxt', '@nuxt/eslint'],
  css: ['~/assets/css/main.css'],
  vite: { plugins: [tailwindcss()] },
  typescript: { strict: true, typeCheck: false },
  // Workspace packages are shipped as TypeScript source.
  build: { transpile: ['@ustozjon/content-renderer'] },
  // Components are referenced by file name (e.g. <NodeForm>, not <CmsNodeForm>) even inside sub-folders.
  components: [{ path: '~/components', pathPrefix: false }],
  // CSP settings (server-only; override with NUXT_CSP_CONNECT_SRC, NUXT_CSP_UPGRADE_INSECURE_REQUESTS,
  // NUXT_CSP_REPORT_URI). The policy itself is built in packages/web-security (docs/security/CSP.md).
  runtimeConfig: { csp: { connectSrc: '', upgradeInsecureRequests: false, reportUri: '' } },
  // Dev/preview: Nitro proxies /api/** to Django so cookies stay same-site. No secrets reach the browser.
  routeRules: {
    '/api/**': { proxy: { to: `${process.env.NUXT_API_ORIGIN ?? 'http://localhost:8000'}/api/**` } },
  },
  i18n: {
    defaultLocale: 'uz',
    strategy: 'prefix_except_default',
    detectBrowserLanguage: { useCookie: true, cookieKey: 'uz_studio_locale', redirectOn: 'root', fallbackLocale: 'uz' },
    locales: [
      { code: 'uz', language: 'uz-Latn-UZ', name: 'O‘zbekcha', file: 'uz.json' },
      { code: 'ru', language: 'ru-RU', name: 'Русский', file: 'ru.json' },
    ],
  },
  app: {
    head: {
      htmlAttrs: { lang: 'uz' },
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'referrer', content: 'strict-origin-when-cross-origin' },
      ],
    },
  },
  nitro: {
    // Pre-compress built assets (gzip + brotli) so the JS budget (NFR-04) holds without a proxy in front.
    compressPublicAssets: true,
    routeRules: {
      '/**': {
        headers: {
          'X-Content-Type-Options': 'nosniff',
          'X-Frame-Options': 'DENY',
          'Referrer-Policy': 'strict-origin-when-cross-origin',
          'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
          'Cross-Origin-Opener-Policy': 'same-origin',
        },
      },
    },
  },
})
