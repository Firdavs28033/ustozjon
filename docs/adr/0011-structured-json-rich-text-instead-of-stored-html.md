# ADR-0011: Structured JSON rich text instead of stored HTML

- Status: Proposed
- Date: 2026-12-11

## Context
Teachers author rich lessons; stored HTML risks XSS and ties content to the web.

## Decision
Store lesson bodies as a JSON document (TipTap/ProseMirror schema subset) validated server-side and rendered by whitelist renderers for web (later Flutter). Math as LaTeX nodes rendered by KaTeX with `trust: false`.

## Alternatives considered
- Sanitized HTML: workable but fragile and web-only.
- Markdown: weak for interactive blocks.

## Consequences
Custom renderer work; strong safety and portability.
