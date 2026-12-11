# Video, Media and Future Live Classroom Architecture

Status: Draft (Phase 0). Recorded teacher videos are **not available initially** [CONFIRMED]. Video infrastructure is
Phase 7 (flag `video`); live classes are Phase 12 (flag `live_classes`, **off**) [CONFIRMED].

## 1. Design goals
1. Missing video never blocks learning: a lesson of type `VIDEO` is optional unless a teacher marks it required
   **and** it is `READY`; topics always have a text/quiz completion path (ARCHITECTURE §4.3).
2. Adding videos later needs only Studio uploads + flag change, not code changes in learning/roadmap modules.
3. Low-bandwidth friendly: adaptive HLS with a low rendition; audio-only option; subtitles.
4. Secure: only entitled, authenticated users get short-lived playback URLs.

## 2. Upload and processing pipeline (Phase 7)

```mermaid
sequenceDiagram
  participant T as Teacher (Studio)
  participant API as media API
  participant S3 as Object storage
  participant W as Celery media worker
  T->>API: POST /studio/media/uploads (filename, size, mime)
  API->>API: authz + size/type limits, create media_asset(UPLOADED)
  API-->>T: presigned PUT URL (short TTL, content-length bound)
  T->>S3: PUT file to quarantine/ prefix
  T->>API: POST /studio/media/{id}/complete
  API->>W: enqueue scan + probe (idempotent by asset id)
  W->>S3: read quarantine object
  W->>W: magic-byte check, ffprobe validation, malware scan (ClamAV)
  W->>W: FFmpeg → HLS renditions (e.g. 240p/360p/720p), thumbnails, audio-only
  W->>S3: write to media/<asset>/ (private bucket)
  W->>API: media_asset READY, emit media.ready
```

- Hard limits (configurable): max size, max duration, allowed containers/codecs. FFmpeg runs in a sandboxed
  container without network, with CPU/time limits (prevents decoder exploits and resource exhaustion).
- Subtitles: WebVTT per locale (`uz`, `ru`), uploaded or (later) AI-drafted then teacher-approved.
- Renditions and bitrates are configuration (`app_setting media.hls_profiles`).

## 3. Playback
- Private bucket; Nginx or CDN serves HLS with **signed, short-lived URLs** (or signed cookies) scoped to the asset
  path. Entitlement check before signing.
- `playback_progress` updated every ~15 s (throttled), idempotent upsert.
- Player: hls.js (lazy-loaded only on video lessons), captions on by default when the child's locale differs from
  the audio language.
- No autoplay; data-saver mode defaults to lowest rendition.

## 4. Interfaces
```python
class StorageBackend(Protocol):      # S3-compatible; MinIO locally (dev only)
    def presign_put(self, key: str, max_bytes: int, ttl_s: int) -> str: ...
    def presign_get(self, key: str, ttl_s: int) -> str: ...
class Transcoder(Protocol):          # FFmpeg local implementation first
    def transcode_hls(self, src_key: str, profiles: list[Profile]) -> TranscodeResult: ...
```
Managed video platforms (provider-hosted transcoding/streaming) can be added as alternative `Transcoder` +
playback adapters if self-hosting cost/ops is higher — decision requires cost comparison and approval.

## 5. Storage and streaming cost drivers
Storage GB-month, egress GB, transcoding CPU-minutes, CDN requests. Numbers are left to BUDGET.md scenarios and
must use official provider pricing at decision time.

## 6. Live classroom (Phase 12, disabled)

### 6.1 Domain model (interfaces only until approved)
`live_session` (course/topic, teacher, scheduled_at, duration, capacity, status `SCHEDULED/LIVE/ENDED/CANCELLED`,
provider, provider_room_ref, recording_asset_id), `live_attendance` (session, student, joined_at, left_at).

### 6.2 Provider abstraction
```python
class LiveProvider(Protocol):
    def create_room(self, session: LiveSession) -> RoomRef: ...
    def issue_join_token(self, room: RoomRef, user: Participant, role: Literal["host","student","observer"]) -> str: ...
    def end_room(self, room: RoomRef) -> None: ...
    def fetch_recording(self, room: RoomRef) -> RecordingRef | None: ...
```
Candidates (not selected; **no paid integration without approval**): self-hosted open-source WebRTC SFU
(e.g. LiveKit, Jitsi) vs. hosted services.

### 6.3 Child-safety rules for live classes
- Students join with camera **off** and microphone **muted** by default; teacher controls unmute; no student-to-student
  private chat; chat (if any) is moderated, teacher-visible, and limited to the session.
- Only teachers with verified accounts host; a second staff member (moderator) can join silently for supervision.
- Recordings: only with explicit parent consent per policy; stored privately; retention configurable.
- Attendance is visible to parents.

### 6.4 Why disabled now
No approved provider, budget, moderation staff schedule or legal review for recording minors.
