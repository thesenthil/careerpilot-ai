# Audio, Transcript & Interview Memory Privacy Policy (Phase 6C–6E)

> **Privacy Router:** `/api/v1/privacy/consents` · **Audio/Memory Endpoints:** `/api/v1/interviews/audio*`, `/api/v1/interviews/memories*`

---

## 1. Strict Opt-Out Defaults (Zero Silent Capture)

Every newly registered CareerPilot AI account initializes all sensitive Phase 6 toggles strictly **`false`**:

| Consent Key | Default | Controls |
|---|---|---|
| `microphone_speech` | `false` | Browser microphone activation in `/voice-interview` |
| `external_speech_provider` | `false` | Disclosure acknowledgment before Web Speech API cloud recognition |
| `voice_audio_recording` | `false` | Local MediaRecorder recording & `POST /sessions/{id}/audio` storage |
| `interview_memory` | `false` | Longitudinal `pgvector` weak/strong insight extraction & cross-session recall |

## 2. Audio Artifact Validation & Lifecycle Controls

- **Triple Gate for Recording Upload:** Upload requires (a) user-level `voice_audio_recording == true` consent, (b) session-level `record_audio_opt_in == true`, and (c) verified binary container headers.
- **File Security:** `AudioArtifactValidator` enforces strict MIME allowlist (`audio/webm`, `audio/ogg`, `audio/wav`, `audio/mp4`, `audio/mpeg`), header magic-byte verification (WebM EBML `1A 45 DF A3`, `OggS`, `RIFF..WAVE`, `ftyp`, `ID3`/MPEG), byte cap (`15 MiB` default), and server-generated UUID paths immune to `../` path traversal.
- **Retention & User Deletion:** Default retention window (`30` days), per-clip deletion (`DELETE /api/v1/interviews/audio/{artifact_id}`), and full account audio purge (`DELETE /api/v1/interviews/audio`).

## 3. Consent-Gated `pgvector` Interview Memory

- Insights (`InterviewMemory` 384-dim vectors) are never saved automatically without `interview_memory == true`.
- Candidates can search (`/memories?q=...`), verify/edit (`/memories/{id}`), toggle `is_active`, delete individual entries, or wipe all memories (`DELETE /memories`).

## 4. PII-Safe Application Logging

Structured JSON request logs log only `trace_id`, route, HTTP status, and latency. Raw transcripts, audio bytes, resumes, and prompts are never written to application logs.
