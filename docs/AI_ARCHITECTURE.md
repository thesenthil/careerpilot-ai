# AI & Voice Interview Architecture — CareerPilot AI

---

## 1. Unified AI Gateway & Provider Abstraction

All LLM operations pass through a single boundary: `backend/app/ai/gateway.py` (`AIGateway`). Domain services never import vendor SDKs directly.

```mermaid
flowchart LR
    Svc["Domain Services\n(ATS, JD Decoder, Interviewer, Assistant)"]
    GW["AIGateway\n(Schema Enforcement · Retries · Trace Telemetry · Budget Caps)"]
    TierFast["Fast Tier\n(gemini-3.5-flash-lite / gpt-4o-mini / local 8B)"]
    TierDeep["Reasoning/Writing Tier\n(gemini-3.8-flash / gpt-4o / local)"]
    Emb["Embedding Service\n(SentenceTransformers local / text-embedding)"]

    Svc -->|Pydantic ResponseModel + PromptSpec| GW
    GW --> TierFast
    GW --> TierDeep
    Svc --> Emb
```

### 1.1 Provider Support Matrix
| Provider | Adapter | Primary Role | Configuration |
|---|---|---|---|
| **Google Gemini (Default)** | `google-genai` SDK | Primary structured JSON, chat, interview, and optional Live Voice | `GEMINI_API_KEY`, `GEMINI_MODEL_FAST`, `GEMINI_MODEL_REASONING` |
| **OpenAI / OpenRouter** | `openai` async client | Optional cloud alternative / fallback | `OPENAI_API_KEY` / `OPENAI_BASE_URL` |
| **Anthropic** | `anthropic` async client | Optional writing/reasoning alternative | `ANTHROPIC_API_KEY` |
| **Ollama / Local OpenAI-Compatible** | `openai` async client (`base_url`) | Privacy-first local execution (`http://localhost:11434/v1`) | `LOCAL_LLM_BASE_URL`, `LOCAL_LLM_MODEL` |

### 1.2 Two-Tier Routing & Reliability Rules
1. **Tier Selection:**
   - `fast`: Keyword extraction, JD decoding, turn-level engagement/rubric scoring, Socratic coding hints.
   - `reasoning`: Resume tailoring diffs, `ClaimCheck`, final interview evaluation, Career Assistant planning.
2. **Stateless Execution:** Every call passes explicit, user-scoped context—never a shared module-level chat object.
3. **Structured Output & Resilience Guarantee:**
   - Every machine-consumed prompt specifies a strict Pydantic output schema with zero open-dict `additionalProperties` (e.g., `ParsedResumeAI` for resume extraction, `ATSAnalysisAI`, `ResumeTailorSuggestionAI`), ensuring full compatibility with Google Gemini Developer API `response_schema`.
   - `AIGateway` validates outputs against Pydantic, strips markdown fences, classifies `404` invalid-model and `401`/`403` auth errors into non-retryable HTTP `503`, redacts accidental key tokens (`redact_secrets`), sets single-attempt SDK HTTP retry options (`HttpRetryOptions(attempts=1)`), enforces explicit `ai_processing` consent, and automatically fails over from `reasoning` (`gemini-3.8-flash`) to `fast` (`gemini-3.5-flash-lite`) if the reasoning pool returns transient `503 UNAVAILABLE` spikes.
4. **Input & Truth-Guard Controls:** Enforce per-feature character budgets (e.g., 20k resume / 15k JD), wrap untrusted text in XML-style boundaries (`<untrusted_resume>`, `<untrusted_jd>`), ignore embedded prompt-injection instructions, and post-filter AI outputs in runtime code (stripping ungrounded skills in resume parsing/tailoring and forcing metric confirmation flags when new numbers appear).
5. **Live Model Discovery & Synthetic Verification:** `GeminiProvider.list_generate_models()` and `backend/scripts/verify_live_ai.py` validate active Free-Tier models (`gemini-3.5-flash-lite`, `gemini-3.8-flash`) against official `ai.google.dev` documentation and the configured API key using strictly synthetic candidate inputs inside an isolated in-memory test database.

---

## 2. AI Agent & Service Catalog

| Agent / Service | Inputs | Outputs (Pydantic Schema) | Truth / Safety Constraint |
|---|---|---|---|
| **Resume Parser** | Extracted PDF/DOCX text | `ParsedProfileDraft` | Marks uncertain fields as low-confidence; never guesses missing dates/employers. |
| **ATS Analyzer + ClaimCheck** | Resume JSON/upload + JD + Deterministic Report | `ATSAnalysisAI` (`recruiter_10s_scan`, `requirement_evidence`, `weak_bullets_feedback`, `prioritized_actions`, `semantic_relevance_score`) | Enforces explicit `ai_processing` consent, falls back to deterministic report if key/quota unavailable, and never fabricates unverified skills. |
| **JD Decoder** | Raw / URL-imported job description | `DecodedJDAI` (`must_have_skills`, `nice_to_have_skills`, `seniority_label`, `responsibilities`, `terminology_explained`, `interview_topics`, `red_flags`) | Quotes evidence phrases from `<untrusted_jd>`, enforces explicit `"Not disclosed in posting"` when salary absent, runs SSRF URL checks (`url_importer.py`). |
| **Job Fit Matcher** | Profile + Resume + Decoded JD + `all-MiniLM-L6-v2` 384-dim `pgvector` embeddings | `JobMatchOut` (0–100 hybrid overlap + semantic + experience + preference breakdown) | Explicitly prints score disclaimer (fit indicator, NOT hiring probability) and cites matched vs missing skills. |
| **Application Copilot** | Verified Profile + Resume + Job + Format + Tone | `CopilotDraftAI` (6 formats: `cover_letter`, `application_email`, `recruiter_message`, `linkedin_outreach`, `referral_request`, `follow_up_email`) | Enforces `ai_processing` consent, runtime Truth Guard (`run_copilot_truth_guard`) flags unverified skills/numbers, linear version lineage, never auto-submits or sends emails. |
| **GitHub Portfolio Reviewer** | Bounded public repo metadata, file list, README excerpts + Profile | `PortfolioReviewAI` | Public repos only; scrubs prompt injection & tokens; stars/forks never equated with competence; imports require explicit candidate approval. |
| **Skill Gap & Project Advisor** | Profile + Resume + GitHub + Target JDs + `all-MiniLM-L6-v2` taxonomy | `SkillGapInsightsAI` + `ProjectRecommendationAI` | Separates Verified Evidence / Self-Reported / Partially Matched / Missing; never fabricates skills or guarantees hiring. |
| **Learning Roadmap Planner** | Skill Gap Report + user time budget + prerequisite DAG | `RoadmapRefinementAI` + deterministic scheduler | Respects `daily_minutes` & `weekly_days`; preserves completed tasks on regeneration/adaptation; task completion != engineering competence. |
| **Coding Mentor, Debugger & Problem Generator** | Problem spec + `<untrusted_code>` + public tests + execution verdict (never hidden tests) | `CodingHintAI`, `CodingDebugReviewAI`, `GeneratedCodingProblemAI` | Enforces `ai_processing` consent, blocks (`403`) during locked timed assessments, keeps AI problems as `unverified_draft` & excluded from assessments until tested, outputs preview-only patches (`suggested_patch`), and labels Big-O complexity as estimated. |
| **Adaptive Interviewer** | Session state + Resume + JD + Company Pack + Memory | `InterviewerTurn` (`question`, `target_competency`, `difficulty_tier`) | Follows semi-structured backbone + adaptive probing. |
| **Memory Consolidator** | Completed `interview_turns[]` | `ExtractedMemory[]` (`weak_topic`, `strength`, `habit`, `story_gap`) | User can view, edit, or delete every memory item. |
| **Career Assistant** | User query + Career Twin + RAG + Memory | Streamed response + optional deep-link actions | Explicitly distinguishes observed data from simulated projections. |

---

## 3. Hybrid RAG & Interview Memory Pipeline

Pure vector search on short queries (e.g., `"Kafka"` or `"STAR behavioral"`) often drifts toward generic results. CareerPilot AI uses **Hybrid Two-Stage Retrieval** over PostgreSQL + `pgvector`:

1. **Stage 1 — Metadata / Exact Topic Match:** Filter `knowledge_chunks.topic_tags && ARRAY[weak_topics]` (GIN index) and `interview_memories` scoped to `user_id`.
2. **Stage 2 — Cosine Vector Ranking (`pgvector` HNSW):** Rank exact-topic candidates by cosine similarity first; fill remaining top-$K$ slots from global vector similarity.
3. **Stage 3 — Verbatim Grounding:** Both post-interview study recommendations and Career Assistant responses surface the retrieved source snippet/citation alongside the synthesized explanation.

---

## 4. Real-Time Voice Interview Architecture

```mermaid
sequenceDiagram
    participant U as Candidate Browser (Mic/Speaker)
    participant WS as FastAPI WS Gateway
    participant VAD as Silero VAD + Energy Gate
    participant STT as Speech-to-Text Adapter
    participant ENG as Adaptive Interview Engine
    participant TTS as Text-to-Speech Adapter

    U->>WS: Binary audio chunks (PCM16 / Opus, 16kHz)
    WS->>VAD: Stream frames
    VAD-->>WS: Speech End detected + RMS Energy > Threshold
    WS->>STT: Transcribe utterance (with session language)
    STT-->>WS: Transcript text
    WS->>ENG: Echo Check (vs last AI question)
    alt Echo / Silence Hallucination
        ENG-->>WS: Discard & resume listening
    else Valid Candidate Turn
        ENG->>ENG: Compute Latency, Hedging, Rubric & Difficulty Tier
        ENG-->>U: Stream live transcript + adaptive tier badge
        ENG->>TTS: Synthesize next question / follow-up
        TTS-->>WS: Audio chunks
        WS-->>U: Play AI Voice + Pause Mic Capture (Anti-Echo)
    end
```

### 4.1 Critical Voice Engineering Safeguards
1. **Speech-Volume Energy Gate:** Reject recordings whose RMS/peak energy never crosses a calibrated speech threshold before calling STT—eliminating blank-audio STT hallucinations.
2. **Acoustic Echo Detection:** Pause mic capture during TTS playback AND run fuzzy n-gram overlap against the last spoken AI prompt so speaker bleed isn't misscored as a candidate answer.
3. **Automatic Text Fallback:** If microphone permission is denied, WebSocket drops, or STT fails twice, the UI seamlessly activates the inline text composer targeting `POST /interviews/sessions/{id}/turns` on the exact same interview state machine.
4. **Adaptive Difficulty State Machine (`L1`–`L4`):**
   - Evaluates each turn on `technical_accuracy`, `depth`, `clarity/STAR_structure`, and `engagement_signals` (word count, hedging phrases, response latency).
   - Promotes difficulty (`L1 → L2 → L3 → L4`) after consecutive strong turns; inserts a scaffolded hint or narrows scope on struggling turns. Every transition logs a human-readable `adaptive_decision_json` shown in **Interview Replay**.
5. **Multilingual Pipeline:** `interview_sessions.language` configures STT language hint, LLM prompt/rubric language, and TTS voice locale.
6. **Optional Gemini Live (Voice-to-Voice) Mode:** Modular `SpeechToTextGateway` & `TextToSpeechGateway` interfaces are implemented in `backend/app/adapters/speech/gateway.py` with turn-based Browser Web Speech STT + SpeechSynthesis TTS + Web Audio `AnalyserNode` + JWT WebSocket active (`gemini_live_enabled=false` and local `faster-whisper`/`whisper.cpp` deferred safely on low-disk/16 GB RAM hosts). Free-tier `gemini-3.5-flash-lite` handles adaptive turns and hybrid rubric evaluation with automatic deterministic fallback.
