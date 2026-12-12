# ADR-0005: Cookie-based sessions for web, tokens later for mobile

- Status: Proposed
- Date: 2026-12-11

## Context
Web clients for children must not store bearer tokens in JS-accessible storage (XSS impact). Flutter apps come later (Phase 12).

## Decision
Use Django server-side sessions in HttpOnly, Secure, SameSite=Lax cookies with CSRF protection for the web apps, served same-site through Nginx. Separate session cookie for Studio with MFA and shorter timeouts. Add short-lived access + rotating refresh tokens only when the mobile app is built.

## Alternatives considered
- JWT in localStorage: XSS can steal tokens.
- JWT in cookies: same CSRF needs as sessions with harder revocation.

## Consequences
Requires same-site deployment and CSRF handling in Nuxt; gives easy revocation and session listing.
