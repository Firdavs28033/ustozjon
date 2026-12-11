# Bilingual Content Architecture

Status: Draft (Phase 0). Covers PRD FR-023, NFR-06 and non-negotiables 1–4.

## 1. Two kinds of text

| Kind | Examples | Storage | Owner |
|---|---|---|---|
| **UI strings** | Buttons, menus, errors, onboarding | Frontend JSON catalogs (`uz.json`, `ru.json`) and Django `.po` files, in git | Developers + content editors via PR |
| **Educational content** | Lessons, questions, explanations, hints, game content, achievement names | Database translation rows | Teachers / content editors in Studio |

## 2. Locales [CONFIRMED + PROPOSED]
- `uz` = Uzbek **Latin** — default and fallback for UI. [CONFIRMED]
- `ru` = Russian. [CONFIRMED]
- `uz-Cyrl` not at launch; adding it must need only data + catalogs, no schema change. [PROPOSED, OD-03]
- Locale codes follow BCP 47. Stored on `User.preferred_locale`.

## 3. Content translation model [PROPOSED]

Each translatable entity has a language-neutral base row and one translation row per locale:

```
Lesson (id, topic_id, type, order, ... non-text fields)
  └── LessonVersion (id, lesson_id, version_no, created_by, created_at, frozen bool)
        └── LessonTranslation (id, lesson_version_id, locale, title, body_json,
                               status, translator_id, reviewer_id, approved_at, source_locale, source_hash)
```

- `status` per translation: `DRAFT → IN_REVIEW → APPROVED → PUBLISHED → ARCHIVED` (+ `CHANGES_REQUESTED`).
- `source_hash` stores a hash of the source-locale text the translation was made from. When the source changes,
  the other translation is flagged **`OUTDATED`** (a derived flag, shown in Studio) and cannot be published until
  re-approved.
- A student sees a lesson body in locale L only if `LessonTranslation(L).status = PUBLISHED`.
  **No silent fallback.** If only the other locale is published, the item is shown with a label naming its available
  language and the child (or parent setting) makes an **explicit choice** to open it in that language (design
  package v1 rule; resolves OD-03b). Studio shows a "missing translation" report.
- Changing the UI language keeps the selected course, progress and in-progress answers.
- Rich text stored as a structured JSON document (ProseMirror/TipTap schema) — not raw HTML — rendered by a
  whitelist renderer. Math stored as LaTeX nodes rendered by KaTeX. This avoids stored XSS and keeps content portable
  to Flutter.

## 4. Questions
- `Question` → `QuestionVersion` (answer key, scoring, difficulty, competencies) → `QuestionTranslation`
  (stem, options text, explanation, hints).
- Answer key is **language-neutral** wherever possible (option IDs, numbers). For short-text answers, accepted
  variants are stored per locale.
- English-subject items: the English text is in the base version (`content_language = en`); uz/ru translations
  hold instructions and explanations only.

## 5. Media translations
- Video/audio: subtitle tracks per locale (WebVTT); audio dubbing per locale optional.
- Images with embedded text should be avoided; if unavoidable, `MediaAsset` has per-locale variants.

## 6. UI string rules
- No user-visible literal strings in Vue templates or DRF responses. CI lint rule (`@intlify/eslint-plugin-vue-i18n`
  `no-raw-text`) and a test that every key exists in both catalogs.
- ICU message format for plurals (Russian has 3+ plural forms; Uzbek has none grammatically).
- Dates/numbers via `Intl` with locale; time zone `Asia/Tashkent` default for display.
- Server error responses carry a stable `code`; the localized `title` is chosen by `Accept-Language`/profile.

## 7. Workflow in Studio
1. Teacher writes the source locale (either `uz` or `ru`).
2. Content editor creates/updates the other translation; Studio shows side-by-side diff against source.
3. Reviewer (HEAD_TEACHER or CONTENT_EDITOR with review permission, not the author) approves.
4. Publish is per-locale; publishing creates an immutable version.
5. Machine translation (optional, Phase 6+ behind `ai_authoring` flag) only pre-fills `DRAFT`; it never publishes.

## 8. Acceptance tests (Phase 2)
- Changing the `uz` source marks the `ru` translation `OUTDATED`.
- A `ru` student never receives an unpublished or `uz`-only lesson body via the API.
- Author cannot approve their own translation.
- Both catalogs have identical key sets.
