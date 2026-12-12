# AI Ustozjon — Architecture and Policy

Status: Draft (Phase 0). AI features ship in Phase 6 behind the `ai_tutor` flag. **No paid AI or speech API is
called before the owner approves a provider and a budget** (BUDGET.md). Until then all AI code uses labelled mocks.

## 1. Principles [CONFIRMED]
1. Ustozjon AI **always identifies itself as an AI** (badge, first-message disclosure, voice intro). It never claims
   to be a human or a real teacher.
2. It is an **educational tutor only**: the subjects enabled for the MVP (those verified in the official exam
   specification via OD-01, per OD-25) and study skills. Off-topic requests get a friendly redirect.
3. It explains using **approved, published content** (RAG). AI-generated content never becomes canonical without
   teacher review (status `DRAFT` until approved in Studio).
4. **Math correctness is verified deterministically** (SymPy / numeric checker); the LLM never decides whether a
   graded answer is correct.
5. Privacy: minimal data sent to providers; no names, phone numbers or exact location in prompts; child audio and
   images **not retained by default**.
6. Parents control access; platform enforces quotas and cost caps.

## 2. Architecture

```mermaid
flowchart TD
  UI[Student UI: chat + avatar] -->|POST message| API[ai_tutor API]
  API --> Quota[Quota & cost guard]
  Quota --> InF[Input safety filter]
  InF --> Ctx[Context builder: lesson, question, mastery summary - pseudonymous]
  Ctx --> RAG[Retriever: published KB chunks, same locale]
  RAG --> Prompt[Prompt assembler: system policy + retrieved passages as quoted data]
  Prompt --> LLM[LLMProvider adapter]
  LLM --> Tools[Structured outputs: explanation, hint, whiteboard actions, verify_math calls]
  Tools --> Math[Deterministic math verifier]
  Tools --> OutF[Output safety filter + grounding check]
  OutF --> Store[Store redacted message + usage]
  OutF -->|SSE stream| UI
  OutF --> TTS[TTSProvider adapter, optional]
  OutF -.flag.-> Mod[Moderation queue]
```

### 2.1 Provider interfaces (ADR-0007)
```python
class LLMProvider(Protocol):
    def generate(self, request: LLMRequest) -> Iterator[LLMChunk]: ...   # streaming, structured output schema
class EmbeddingProvider(Protocol):
    def embed(self, texts: list[str], locale: str) -> list[list[float]]: ...
class TTSProvider(Protocol):
    def synthesize(self, text: str, locale: str, voice: str) -> AudioResult: ...  # returns audio + viseme timings if available
class STTProvider(Protocol):
    def transcribe(self, audio: bytes, locale: str) -> Transcript: ...
class ModerationProvider(Protocol):
    def classify(self, text: str, locale: str) -> SafetyVerdict: ...
```
Implementations: `MockLLMProvider` (deterministic canned answers prefixed `[MOCK]`), `MockTTSProvider` (silent or
pre-recorded sample marked mock), later real adapters. Provider and model are recorded on each `ai_message`.

### 2.2 RAG
- Corpus: **only `PUBLISHED` translations** of lessons, explanations, hints and glossary entries; re-indexed on
  `content.published`; removed on archive.
- Chunking by semantic block (~300–500 tokens) with locale and source version ID; retrieval filtered by locale and
  course; top-k with a minimum similarity threshold. If nothing relevant is found, the tutor says so and suggests a
  lesson rather than inventing.
- Storage: pgvector in the main PostgreSQL (no separate vector DB at MVP).

### 2.3 Structured whiteboard actions (Phase 11)
The LLM returns JSON actions from a fixed schema (`write_text`, `draw_number_line`, `draw_fraction_bar`,
`highlight_step`, `render_latex`). The client renders only whitelisted actions; no free HTML/SVG from the model.

### 2.4 Avatar and lip-sync
Phase 6: talking animation driven by TTS audio amplitude (no provider dependency). Phase 11: viseme timings if the
chosen TTS provider returns them; otherwise a lightweight phoneme approximation.

## 3. Safety pipeline
| Layer | Control |
|---|---|
| Access | Flag on; parent `ai_enabled`; consent recorded; account in good standing; **AI unavailable during rated attempts and mock exams** |
| Quota | Per-child daily messages/minutes (parent-set ≤ platform max); per-message token cap; global daily spend cap → AI pauses with friendly message |
| Input filter | Length limit; PII detector (phone, address, full names) → warn child and redact before sending; self-harm/abuse/sexual/violence classifier → safe response + moderation flag (no diagnosis, show trusted-adult guidance) |
| Prompt-injection defence | System policy separated from user text; retrieved content wrapped as quoted data; model has **no tools with side effects** (cannot change grades, rewards, accounts); output schema validation; refuse "ignore previous instructions" patterns gracefully |
| Output filter | Topic/age-appropriateness classifier; grounding check against retrieved passages for factual claims; math claims re-checked by verifier; links stripped |
| Human loop | Children can report an answer; flagged items go to MODERATOR queue; recurring issues feed back into prompts/content |
| Logging | Redacted transcripts, 30-day default retention [PROPOSED]; parents see summaries (OD-13) |

## 4. Provider alternatives (to evaluate in Phase 6 — no selection yet)

### 4.1 LLM
| Option | Notes to evaluate |
|---|---|
| Hosted frontier LLM APIs (e.g. Anthropic Claude, OpenAI, Google Gemini) | Uzbek/Russian quality, structured output, latency from Uzbekistan, **terms for products used by minors**, data retention/zero-retention options, cross-border data transfer legality, price per token from official pricing page at decision time |
| Open-weight models self-hosted | No per-token fee but GPU hosting cost; quality in Uzbek must be benchmarked; operational burden |
Example policy reference: Anthropic publishes [guidelines for organizations serving minors](https://support.claude.com/en/articles/9307344-responsible-use-of-anthropic-s-models-guidelines-for-organizations-serving-minors)
that require additional safeguards; every candidate provider's equivalent terms must be reviewed by a qualified
lawyer before contracting (SECURITY.md §Regulatory).

### 4.2 Speech (TTS/STT)
Providers advertising Uzbek support (from their public pages, **not yet tested**): ElevenLabs
([TTS](https://elevenlabs.io/text-to-speech/uzbek)), AssemblyAI ([STT](https://www.assemblyai.com/languages/uzbek)),
Gladia ([STT](https://www.gladia.io/product/languages/uzbek)), Aisha (Uzbek-focused, [TTS](https://aisha.group/en/tts-uzbek)),
major clouds (Azure/Google — coverage for `uz` to verify), and open-source models (e.g. Whisper-family STT, MMS-TTS)
for self-hosting.

Evaluation criteria: Uzbek Latin and Russian quality judged by native-speaking teachers on a fixed test script;
child-voice STT accuracy (tested only with **consented adult volunteers or synthetic audio**, never real children
in Phase 0–6); latency; viseme output; data retention and training-use terms; local data-residency options;
licence of open models; cost per minute from official pages at decision time.

### 4.3 Recommended default path [PROPOSED]
1. Phase 6 starts with text chat + TTS only (STT off), cached TTS for static lesson narration (synthesize once,
   store, reuse) to cut cost.
2. A 2-week provider bake-off using a fixed bilingual evaluation set and a hard spend limit approved by the owner.
3. Decision recorded as an ADR with cost model numbers filled from official pricing pages.

## 5. Cost-control strategy
- **Budget envelope**: monthly AI budget configured as `app_setting`; spend tracked from provider usage counters per
  request; at 80% → alert; at 100% → AI disabled except cached content.
- Per-child quotas (default proposal: 30 messages/day, 10 min TTS/day — to be confirmed with budget).
- Caching: identical hint/explanation requests for the same question version and locale served from cache.
- Model routing: small/cheap model for classification and simple hints; larger model only for multi-step explanations.
- Prompt budget: retrieved context capped; conversation history summarized after N turns.
- Pre-generated content: teacher-approved explanations for every question reduce live generation.
- Cost formula (filled at provider decision):
  `monthly_cost ≈ active_students × messages_per_day × days × (tokens_in × price_in + tokens_out × price_out) + tts_minutes × price_tts`.

## 6. AI-assisted authoring (Phase 11, flag `ai_authoring`)
Teachers may request draft questions/explanations/translations. Output is saved as `DRAFT`, marked
"AI-assisted", must pass normal review by a human who is not the requester, and math answers are machine-verified.

## 7. What AI Ustozjon must never do
Claim to be human; give medical, legal, religious or political advice; collect personal details; discuss romantic,
sexual or violent topics; encourage secrecy from parents; promise exam results; grade official tests; message a
child unprompted; contact third parties.
