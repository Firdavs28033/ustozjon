# ADR-0003: Versioned content with independent per-locale translations

- Status: Proposed
- Date: 2026-12-11

## Context
All educational content needs uz/ru translations with independent approval, version history, and published content must be immutable so exam snapshots and progress stay valid.

## Decision
Base entity → immutable `*Version` rows → `*Translation` rows per locale with their own workflow status and `source_hash`. Publishing freezes a version. Students only see `PUBLISHED` translations in their locale.

## Alternatives considered
- JSON field with all locales in one row: simpler queries but no per-locale workflow or audit.
- django-modeltranslation (column per locale): schema change per new locale.

## Consequences
More tables and joins; mitigated by selectors that load published content and caching keyed on version IDs.
