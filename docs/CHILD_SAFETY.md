# Child Safety and Privacy Policy (Engineering)

Status: Draft (Phase 0). This is an **engineering policy**, not a legal privacy notice. The public privacy notice
and terms must be written with a qualified lawyer (SECURITY.md §6). No compliance is claimed.

## 1. Commitments [CONFIRMED]
- No unmoderated private messaging involving children.
- No targeted advertising; no advertising at all at launch [PROPOSED].
- No gambling mechanics, no manipulative monetization, no paid ranking advantages.
- No invasive surveillance or biometric anti-cheat by default.
- No real student data in development, testing or demos.
- AI always identifies itself as AI; AI opponents are never presented as real children.

## 2. Data minimization — what we collect about a child [PROPOSED]
| Field | Why | Visible to |
|---|---|---|
| Pseudonymous display name (moderated) | Leaderboards, UI | Public boards (if allowed by parent) |
| First name (optional, private) | Personalized greeting | Child, linked parents |
| Birth **year** (not full date) | Age-appropriate content, legal age checks | Parents, system |
| Grade | Curriculum | Parents, system |
| Region/district | Regional boards, analytics | District shown only as aggregate |
| Learning data (answers, mastery, events) | Core service | Child, parents, assigned teachers (agg otherwise) |
| AI transcripts (redacted) | Safety, quality | Moderators for flagged items; parents summaries (OD-13) |
| Avatar configuration | Gamification | Public (pre-approved assets only) |
**Not collected:** child's phone, e-mail, photo, school name, exact address, precise geolocation, contacts,
biometric data, voice recordings (unless STT feature is explicitly enabled — then processed transiently, not stored).

## 3. Parental consent and control
- Parent verifies phone/e-mail, accepts the versioned consent document **before** a child profile is created.
- Consent is per child and recorded with document version and timestamp (`consent_record`).
- New consent required when purposes materially change (e.g. enabling voice input, enabling live classes).
- Withdrawal → child access suspended → deletion workflow started (with a grace period to export, [PROPOSED] 14 days).
- Parental controls: daily time limit, AI on/off and quotas, voice on/off, public ranking visibility,
  friend connections approval (P2).
- **Parent gate** in the child app before settings, links, purchases (an adult-oriented challenge, not a security control).

## 4. Interaction safety
- No free-text communication between users. Future social features use preset messages/emotes only.
- Friend connections (P2) require both parents' approval.
- Nicknames: blocklist (uz/ru/en incl. transliterations and digit substitutions) + moderator approval before public.
- Reporting: children can report AI answers or content with one tap; moderator SLA [PROPOSED] 24 h.
- Safeguarding escalation: if a child discloses harm to the AI tutor, the response is supportive, encourages talking
  to a trusted adult and shows locally relevant helpline information (to be confirmed with an expert); the item is
  flagged to moderators. The platform does not attempt diagnosis. [OPEN OD-14: escalation protocol to parents/authorities requires legal and child-protection advice]

## 5. Wellbeing by design
- Session length nudges ("time for a break") configurable; respects parent daily limit.
- No streaks, artificial urgency or promotional countdowns; timers only in exams and competitive events [CONFIRMED].
- Subscription offers and payment controls only in the parent portal [CONFIRMED].
- No imagery implying government affiliation [CONFIRMED].
- No notifications to children at night (22:00–07:00 local) [PROPOSED]; no guilt-based messages.
- Mistakes framed positively; no public display of failures.
- Leaderboards optional to view; parent can hide child.

## 6. Retention and deletion [PROPOSED defaults, configurable]
| Data | Retention |
|---|---|
| AI message content | 30 days, then deleted (usage counts kept aggregated) |
| Raw audio/images for AI | Not stored (transient processing only) |
| Learning events | While account active; aggregated/anonymized after deletion |
| Exam attempts | While account active |
| Audit events | 1 year (security) |
| Payment events | As required by accounting law (lawyer to confirm) — kept, but de-linked from child data |
| Backups | Encrypted; rolling window (e.g. 30 days) — deleted data disappears from backups as they expire |
| Deleted account | PII fields erased/anonymized within 30 days; ledgers keep anonymized rows for integrity |
Deletion is implemented by a tested service that walks all `pii=True` fields (DATABASE §1).

## 7. Development and testing rules
- Synthetic data only (factories). Seed data uses obviously fictional names.
- No production database copies to dev/staging. If a production bug needs data, investigate in production with
  audited access, or use an anonymized extract approved by the owner.
- Demo accounts are synthetic and clearly labelled.
- Screenshots for docs/marketing use synthetic accounts only.

## 8. Third parties
- Every third-party processor (hosting, SMS, AI, speech, payments, analytics, error tracking) is listed in a
  processor register with data shared, location, retention and legal basis before use.
- No third-party analytics/ads SDKs in the child app. First-party, privacy-preserving analytics only [PROPOSED].
- No third-party fonts/CDNs that leak IPs from the child app (self-host assets).

## 9. Staff
- Background checks for staff with access to child data or live classes (owner/HR decision) [OPEN].
- Least-privilege roles; all staff reads of child data audited; quarterly access review.

## 10. Parent sign-in methods (ADR-0012)

Children keep username + PIN; the passwordless methods sign in parents only and never open a child or staff
session. A Telegram account proves nothing about age or parental status, so parental consent stays an explicit,
versioned step. The sign-in screen shows no paid-plan promotion; the bot sends no advertising, promotional or
urgency messages.
