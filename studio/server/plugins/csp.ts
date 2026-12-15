import { HTML_CHUNK_KEYS, addNonce, buildCsp, cspOptionsFromConfig, generateNonce } from '@ustozjon/web-security'

// Content-Security-Policy with a fresh nonce per server-rendered response (docs/security/CSP.md, F-03).
// Production builds only: the Vite dev server needs inline scripts and websockets that the policy refuses.
export default defineNitroPlugin((nitroApp) => {
  if (import.meta.dev) return
  nitroApp.hooks.hook('render:html', (html, { event }) => {
    const nonce = generateNonce()
    for (const key of HTML_CHUNK_KEYS) html[key] = html[key].map((chunk) => addNonce(chunk, nonce))
    const config = useRuntimeConfig(event)
    setResponseHeader(event, 'Content-Security-Policy', buildCsp(cspOptionsFromConfig(nonce, config.csp ?? {})))
  })
})
