# UI Screen Specifications (from Design Package v1)

Source: owner's design package (2026-12-11), adapted to Phase 0 requirements. Routes are proposals; feature IDs
refer to [`../governance/FEATURE_INVENTORY.md`](../governance/FEATURE_INVENTORY.md). Mockup files (not in git):
`01-student-dashboard.png` … `06-parent-dashboard.png`. Conflicts and their resolution: [`DESIGN_PACKAGE_REVIEW.md`](DESIGN_PACKAGE_REVIEW.md).

Navigation: no "Kutubxona" (Library) item in the MVP; published lessons open through the learning roadmap (OD-28).

Shared rules for every screen: loading, empty, error, forbidden and feature-unavailable states; no sample names,
scores, events or countdowns in production defaults; role and ownership checks at the API; no personal details on
public boards; deterministic, labelled fixtures for visual review; XP, U-Coin, U-Rating and grades never derived from
browser state; single active UI language; widths 360 / 768 / 1440 px verified in both locales.

## 01 · Student home — `/learn` (Student app)
| Element | Feature | Phase | Flag |
|---|---|---|---|
| Greeting, resume action, quick links (lesson, quick test) | F-21, F-23 | 3 | — |
| Learning map with completed/current/available/locked nodes + ordered-list alternative | F-18, F-23 | 3 | — |
| Subject progress (only subjects enabled for the MVP per OD-25) | F-22, F-33 | 3 | — |
| AI Ustozjon greeting bubble | F-44 | 6 | `ai_tutor` (static mascot greeting without AI before Phase 6) |
| XP level, U-Coin, U-Rating cards | F-34, F-35, F-38 | 5 | `ucoin`, `rating` |
| Daily missions, recent achievements | F-36 | 5 | `missions` |
| Own rank summary (national/regional/district/friends) | F-39, F-40 | 5 / 11 | `leaderboards`, `friend_boards` |
| Arena, Games, Exam simulator shortcuts | F-60, F-42, F-30 | 11 / 5 / 4 | `arena`, `games`, `mock_exams` |
**Acceptance:** resume opens the expected activity; a new student is sent to the diagnostic or first eligible topic;
locked node explains prerequisites in text; empty states for missing rankings/history; a confirmed reward updates each
counter exactly once. **Departures from mockup:** no flags/state symbols (C1, C2); no streak mechanics (C5) — owner decisions 2026-12-12.

## 02 · AI Ustozjon — `/learn/tutor`
| Element | Feature | Phase | Flag |
|---|---|---|---|
| Avatar with visible "AI" badge, subject/lesson selector, lesson plan | F-44, F-46 | 6 | `ai_tutor` |
| Conversation, suggested prompts, text composer, retry | F-44, F-50 | 6 | `ai_tutor` |
| Audio playback | F-46 | 6 | `ai_voice` |
| Microphone input with listening/processing/stop states | F-47 | 11 | `ai_stt` |
| "Start practice" for current topic | F-25 | 4 | — |
**Acceptance:** full text exchange with voice disabled or permission denied; failed request preserves input; locale
change keeps lesson and switches response language; mock replies labelled `[MOCK]`; parent AI controls respected;
unavailable during rated attempts. **Departures:** no "Onlayn"/hang-up call metaphor implying a human (C12); no Premium card (C3).

## 03 · Lesson and practice — `/learn/lessons/:id`
| Element | Feature | Phase | Flag |
|---|---|---|---|
| Title, breadcrumb, lesson progress, objectives | F-12, F-13 | 2–3 | — |
| Published text/interactive content (main area at launch) | F-13, F-16 | 2 | — |
| Video player with captions and resume position | F-52 | 7 | `video` |
| Tabs: content, examples, exercises, topic quiz | F-13, F-25 | 2–4 | — |
| Question with selection, submit, explanation, status | F-25 | 4 | — |
| Exam flow (separate, server clock, autosave, release rules) | F-30 | 4 | `mock_exams` |
**Acceptance:** lesson usable with no video; saved attempt resumes at the same question; repeated submission creates no
duplicate attempt or reward; accessible feedback (text + icon, not color only); exam keys/grading hidden until the configured
release point. **Departures:** one UI language at a time (C10).

## 04 · League, competitions, games — `/learn/league`
| Element | Feature | Phase | Flag |
|---|---|---|---|
| Rankings tab: national/region/district (+ friends P2), season and subject filters, own standing | F-38, F-39, F-40 | 5 / 11 | `leaderboards`, `friend_boards` |
| League card (Bronze…Elite) | F-38 | 5 | `rating` |
| Mini-games tab | F-42, F-43 | 5 / 11 | `games` |
| Competitions/Arena: queue, active match, reconnect, results; AI practice labelled | F-60 | 11 | `arena` |
| Tournament calendar | F-61 | 12 | `arena_tournaments` |
**Acceptance:** filters update standings and own rank consistently; unranked/provisional account sees a qualification
explanation; disabled competitions show an availability message; reconnect restores round without duplicate submission.
**Departures:** rank by U-Rating with moderated aliases, not XP and names (C4); no live participant counters or promotional
countdowns; timers only for active rounds and joined events (C6); no Premium card (C3); Arena win does not grant XP (C14).

## 05 · Ustozjon Studio — `/studio` (separate Studio app, ADR-0006)
| Element | Feature | Phase | Flag |
|---|---|---|---|
| Role-aware stats, quick actions, tasks | F-12 | 2 | `studio` |
| Content tree Subject → Course → Module → Topic → Lesson (OD-24) with ordering, prerequisites, versions, uz/ru editing and preview | F-12, F-14, F-15, F-18 | 2–3 | — |
| Workflow Draft → In Review → Approved → Published → Archived with capability checks | F-15 | 2 | — |
| Question bank, tests, exam templates | F-25, F-28, F-29 | 4 | `bulk_import` |
| Translation management | F-14 | 2 | — |
| Video upload and processing states | F-52 | 7 | `video` |
| Live class schedule ("coming soon" only) | F-53 | 12 | `live_classes` (off) |
| Student results/analytics (scoped, aggregated) | F-62 | 11 | `teacher_analytics` |
| AI assistant for authoring | F-51 | 11 | `ai_authoring` |
**Acceptance:** authorized teacher saves a draft and previews both locales; reviewer (not the author) approves; published
content appears per release settings; unauthorized edits rejected by API; failed saves keep edits with retry; unavailable
video/live never block publishing other activities.

## 06 · Parent dashboard — `/parent`
| Element | Feature | Phase | Flag |
|---|---|---|---|
| Child selector, add child | F-03, F-54 | 1 / 8 | — |
| Summary metrics, activity, subject mastery chart with text summary, roadmap | F-54, F-33 | 8 | — |
| Readiness labelled as preparation indicator from platform results | F-54 | 8 | — |
| Achievements, notifications | F-36, F-66 | 8 | `notifications` |
| Safety & privacy controls: screen time, AI limits, profile/ranking visibility | F-55 | 8 | — |
| Subscription status and management | F-58 | 8 | `billing` |
**Acceptance:** switching children refreshes all child cards and clears stale data; direct access to an unlinked child is
rejected by the API; charts have equivalent text; failed setting update restores confirmed value with a recovery action.
**Departures:** no "communication & community" control (C7); no state symbols in banners (C1).
