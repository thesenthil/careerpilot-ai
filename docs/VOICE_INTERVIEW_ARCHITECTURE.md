# Real-Time Voice Interviewer Architecture (Phase 6C)

> **Gateway:** `backend/app/adapters/speech/gateway.py` · **Session WS Manager:** `backend/app/modules/interviews/voice_manager.py` · **UI Route:** `/voice-interview`

---

## 1. Modular Gateway Design

CareerPilot AI separates speech transport from core interview logic behind explicit provider protocols:

- `SpeechToTextGateway` (`BrowserWebSpeechMetadataAdapter` active default; `FasterWhisperDisabledAdapter` preserved cleanly for future local CPU/GPU deployment)
- `TextToSpeechGateway` (browser `SpeechSynthesis` default)
- `AudioArtifactValidator` (MIME allowlist, magic-byte header verification, byte size cap, UUID-scoped storage)
- `VoiceSessionManager` (JWT-authenticated FastAPI WebSocket `/api/v1/interviews/ws/{session_id}`)

## 2. Active Browser-Native Turn-Based Voice Pipeline

1. **Pre-Session Consent & Vendor Disclosure:** Microphone capture and vendor cloud processing (`SpeechRecognition` / `SpeechSynthesis`) stay disabled by default (`microphone_speech = false`, `external_speech_provider = false`) and disclose clearly when browser speech engines route audio to vendor cloud services.
2. **Audio Activity Meter:** Live Web Audio API `AnalyserNode` waveform/level indicator on `/voice-interview`.
3. **Speech Capture & Editable Transcripts:** Push-to-talk or auto-stop capture populates an editable transcript box (`web_speech` or `web_speech_edited`) before turn submission so recognition errors do not unfairly penalize candidates.
4. **Transport & Fallback:** Turn transcripts dispatch over JWT-authenticated WebSocket (`submit_turn` / `turn.result`) with instant one-click switch to **Text Input Fallback** without losing session state.
5. **Interviewer Playback Controls:** Question synthesis via `SpeechSynthesis` with Stop Speaking, Replay Question, and Mute toggles.

## 3. Deferred High-Footprint Voice Engines

- **Gemini Live (`bidiGenerateContent`):** `gemini_live_enabled=false`. Current free-tier Gemini configuration does not expose verified bidirectional live audio sessions cleanly without risking quota instability; turn-based `STT -> Adaptive Engine -> LLM -> TTS` remains primary.
- **Local `faster-whisper` / `whisper.cpp`:** `local_stt_installed=false`. Deferred cleanly because `C:` system drive space is critically constrained and the target workstation has `15.72 GB` total RAM (~`2.6 GB` typical free headroom), where larger local ASR weights risk memory exhaustion.
- **Phase 5 Execution Security:** `CODE_EXECUTION_ENABLED=false` remains enforced; coding exercises in interviews stay conceptual or execute exclusively inside the isolated `:memory:` SQLite read-only sandbox.
