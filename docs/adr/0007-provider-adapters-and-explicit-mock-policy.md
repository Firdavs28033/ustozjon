# ADR-0007: Provider adapters and explicit mock policy

- Status: Proposed
- Date: 2026-12-11

## Context
AI, speech, payments, storage and live video are external, cost money and must not be called without approval. Development must still work.

## Decision
Each external capability has a Python interface (`LLMProvider`, `EmbeddingProvider`, `TTSProvider`, `STTProvider`, `PaymentProvider`, `StorageBackend`, `Transcoder`, `LiveProvider`). Development uses mocks named `Mock*` whose responses are visibly marked (`[MOCK]`). A startup check refuses any `Mock*` provider when `ENVIRONMENT=production`.

## Alternatives considered
- Calling providers directly from views: lock-in, no cost control.

## Consequences
Small amount of interface code; enables provider comparison and cost caps.
