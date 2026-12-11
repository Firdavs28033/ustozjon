# Gamification, Ranking and Fairness Rules

Status: Draft (Phase 0). All numbers below are **[PROPOSED] defaults stored as configuration**, editable in Studio
with audit. Nothing is hardcoded.

## 1. Three separate currencies of progress [CONFIRMED]

| System | Measures | Earned by | Spent on | Public? |
|---|---|---|---|---|
| **XP** | Learning progress / effort on approved activities | Completing lessons, practice, revision, missions | Nothing (levels only) | Own level visible to self/parent; not on public boards |
| **U-Coin** | Non-monetary reward | Milestones, achievements, missions | Cosmetic avatar/world items | No |
| **U-Rating** | Demonstrated knowledge | Only **rated** comparable assessments | Nothing | Yes, pseudonymous |

Hard rules [CONFIRMED]: no buying XP/U-Coin/U-Rating; no paid boosts; no random paid rewards (loot boxes);
no gambling mechanics (no spins, chests with random contents bought with anything); no trading between users;
no punitive engagement (no streak loss penalties, no "your friend passed you!" pressure pushes).

## 2. XP rules [PROPOSED defaults]
| Event | XP | Idempotency key |
|---|---|---|
| Lesson (required activity) completed first time | 20 | (student, lesson_version, `lesson_complete`) |
| Practice question correct (first correct per question per day) | 2 | (student, question, date) |
| Mistake resolved in mistake notebook | 5 | (student, mistake_entry) |
| Spaced revision completed | 10 | (student, competency, review_due_date) |
| Mock exam completed (any score) | 50 | (student, attempt) |
| Daily mission completed | 15 | (student, mission, period_start) |
- **Daily XP cap** 300 [PROPOSED] — after the cap no further XP is awarded that day (learning still counts for mastery), which removes any incentive to grind.
- Repeating the same easy item does not award XP again (key above).
- Levels: `level = floor(sqrt(total_xp / 50))` [PROPOSED], purely cosmetic.

## 3. U-Coin rules [PROPOSED]
- Earned on achievements, mission completion, level-ups. Typical: 5–30 coins.
- Shop contains only cosmetic items with **fixed, visible prices**; purchase is deterministic (no randomness).
- Balance cannot go negative (row lock + CHECK). Purchases idempotent.
- U-Coin has no exchange to real money and cannot be bought. Any future paid cosmetics require a separate owner
  decision and child-safety review (default: **never**).

## 4. Achievements, missions, quests
- Rule engine with declarative JSON rules (e.g. `{"event":"lesson.completed","count":10,"subject":"MATH"}`),
  evaluated by consumers of domain events. Rules validated against a schema in Studio.
- Daily missions: max 3 per day, achievable in ≤ 20 minutes total, educational (e.g. "fix 2 mistakes").
- Missing a day has **no penalty**. **No streak mechanics** [CONFIRMED 2026-12-12]: no streak counters, streak
  rewards or loss warnings. A neutral statistic "days learned this week" may be shown to the child and parent.
- No artificial urgency or promotional countdowns; timers only for exams and competitive events [CONFIRMED].
- Educational quests: ordered sets of lessons/games with a story; content configured in Studio.

## 5. U-Rating [PROPOSED, ADR-0010]
- Elo-style rating per student overall and per subject, per season.
  `E = 1/(1+10^((D_item − R)/400))`, `R' = R + K·(S − E)` summed over items in a rated attempt; `K = 32` while
  provisional, then 16; `D_item` = calibrated item difficulty.
- Only **rated** modes affect rating: rated quizzes with fixed time and calibrated items, mock exams in `RATED`
  mode, Arena matches (Phase 11). Free practice never changes rating.
- **Provisional** until 30 rated items; provisional students are not shown on public boards.
- Seasons [PROPOSED]: quarterly; soft reset `R_new = 1000 + 0.5·(R_old − 1000)`.
- Rating history is append-only (`rating_event`), unique per (student, attempt).

## 6. Leagues
Bronze, Silver, Gold, Platinum, Diamond, Elite [CONFIRMED names]. Thresholds are configuration per season
[PROPOSED initial: rating-based bands or percentile-based — OD-11]. Recommended default: percentile bands
(Bronze bottom 40%, Silver next 25%, Gold 15%, Platinum 10%, Diamond 7%, Elite top 3%) recomputed nightly, because
fixed rating thresholds drift as the population grows.

## 7. Leaderboards
Competitive rankings use **U-Rating only, never XP**, and display **safe pseudonyms** only [CONFIRMED 2026-12-12].

- Scopes: national, region, district, subject, season [P1]; friends, group [P2, parent-approved connections only].
- Rows: rank, pseudonym, avatar, league, rating. No real names, schools, photos, ages or exact location.
- Parents can hide a child from public boards (child still sees own rating).
- Small-scope protection: district boards with fewer than 20 rated students show only league counts, not ranks,
  to reduce re-identification [PROPOSED].
- Computed in Redis sorted sets; snapshot to DB hourly; "your position" always computed server-side.

## 8. Fairness and anti-cheat [PROPOSED]
| Threat | Control |
|---|---|
| Answer sharing / looking up keys | Keys never leave server; randomized item selection from calibrated pools; option shuffling; exposure control (items retired from rated pools after N uses) |
| Replaying attempts | Rated attempt windows; same item not re-served in rated mode within a season |
| Bots / scripted answering | Server timing; per-item minimum plausible time; throttles; anomaly scoring (speed + accuracy patterns) → `integrity_signal` for human review |
| Multiple accounts | One child profile per parent-verified identity heuristic (same parent phone), new accounts provisional |
| Duplicate reward events | Unique constraints on ledgers; idempotency keys; outbox at-least-once + idempotent consumers |
| Rating farming via easy items | Rating gain depends on item difficulty vs rating (Elo), low gain for easy items |
| Collusion in Arena (Phase 11) | Rated matches only via random matchmaking; friend matches unrated |
- **No invasive measures**: no webcam, microphone, screen recording, biometric or device fingerprinting beyond
  standard security logs [CONFIRMED].
- Sanctions are human-reviewed; default action is excluding a suspicious result from rating, never public shaming.
- Transparency: a child-friendly "How rating works" page.

## 9. Accuracy statement
Ratings reflect performance on Ustozjon's own rated assessments only. They are **not** predictions of exam results
or admission chances and are labelled accordingly.
