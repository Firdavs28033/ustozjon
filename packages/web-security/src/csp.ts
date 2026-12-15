/**
 * Content-Security-Policy for the Nuxt apps (student/parent app and Studio). SECURITY T4, auth review F-03.
 *
 * Policy decisions (docs/security/CSP.md):
 * - Scripts: only same-origin files plus inline scripts that carry the per-response nonce (Nuxt's SSR config and
 *   payload scripts). No 'unsafe-inline', no 'unsafe-eval', no third-party hosts. Inline event handlers are blocked.
 * - Styles: same-origin stylesheets plus inline styles. Inline styles stay allowed because KaTeX output and Vue
 *   `:style` bindings render `style="..."` attributes; CSS cannot execute script, so this is a documented tradeoff.
 * - Everything else is same-origin only; plugins, framing, <base> and foreign form targets are refused.
 */

export interface CspOptions {
  nonce: string
  /** Extra origins for fetch/XHR/WebSocket, e.g. an API on another origin. Same-origin is always allowed. */
  connectSrc?: string[]
  /** Add upgrade-insecure-requests (only behind HTTPS). */
  upgradeInsecureRequests?: boolean
  /** Optional reporting endpoint (report-uri). */
  reportUri?: string
}

const NONCE_PATTERN = /^[A-Za-z0-9+/_-]{16,}={0,2}$/
const ORIGIN_PATTERN = /^(https|wss):\/\/[a-z0-9.-]+(:\d{1,5})?$/i

export function generateNonce(): string {
  const bytes = new Uint8Array(18)
  globalThis.crypto.getRandomValues(bytes)
  let binary = ''
  for (const b of bytes) binary += String.fromCharCode(b)
  return btoa(binary)
}

export function buildCsp(options: CspOptions): string {
  if (!NONCE_PATTERN.test(options.nonce)) throw new Error('CSP nonce must be a base64 value of at least 16 chars')
  const extraConnect = (options.connectSrc ?? []).filter((origin) => {
    if (!ORIGIN_PATTERN.test(origin)) throw new Error(`Invalid CSP connect-src origin: ${origin}`)
    return true
  })
  const directives: [string, string[]][] = [
    ['default-src', ["'self'"]],
    ['script-src', ["'self'", `'nonce-${options.nonce}'`]],
    ['script-src-attr', ["'none'"]],
    ['style-src', ["'self'", "'unsafe-inline'"]],
    ['img-src', ["'self'", 'data:', 'blob:']],
    ['font-src', ["'self'", 'data:']],
    ['connect-src', ["'self'", ...extraConnect]],
    ['media-src', ["'self'", 'blob:']],
    ['worker-src', ["'self'"]],
    ['manifest-src', ["'self'"]],
    ['object-src', ["'none'"]],
    ['frame-src', ["'none'"]],
    ['frame-ancestors', ["'none'"]],
    ['base-uri', ["'none'"]],
    ['form-action', ["'self'"]],
  ]
  const parts = directives.map(([name, values]) => `${name} ${values.join(' ')}`)
  if (options.upgradeInsecureRequests) parts.push('upgrade-insecure-requests')
  if (options.reportUri) parts.push(`report-uri ${options.reportUri}`)
  return parts.join('; ')
}

/** Add the nonce to every <script> and <link rel="modulepreload"> tag in a server-rendered HTML chunk. */
export function addNonce(html: string, nonce: string): string {
  if (!NONCE_PATTERN.test(nonce)) throw new Error('invalid nonce')
  return html
    .replace(/<script(?![^>]*\snonce=)(?=[\s>])/gi, `<script nonce="${nonce}"`)
    .replace(/<link(?![^>]*\snonce=)(?=[^>]*\brel="modulepreload")/gi, `<link nonce="${nonce}"`)
}

/** Chunks of Nuxt's `render:html` context that may contain script tags. */
export const HTML_CHUNK_KEYS = ['head', 'bodyPrepend', 'body', 'bodyAppend'] as const

export interface CspRuntimeConfig {
  connectSrc?: string
  upgradeInsecureRequests?: boolean | string
  reportUri?: string
}

/** Build options from environment-style values (comma-separated origins, "true"/"false"). */
export function cspOptionsFromConfig(nonce: string, config: CspRuntimeConfig): CspOptions {
  const connectSrc = (config.connectSrc ?? '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)
  const upgrade = config.upgradeInsecureRequests === true || config.upgradeInsecureRequests === 'true'
  return { nonce, connectSrc, upgradeInsecureRequests: upgrade, reportUri: config.reportUri || undefined }
}
