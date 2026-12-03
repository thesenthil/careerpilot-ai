"""Protocol interfaces & safe adapters for modular STT/TTS & opt-in audio uploads."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

from app.core.config import Settings

ALLOWED_AUDIO_MIME_TYPES: frozenset[str] = frozenset(
    {
        "audio/webm",
        "audio/ogg",
        "audio/wav",
        "audio/x-wav",
        "audio/wave",
        "audio/mp4",
        "audio/mpeg",
    }
)


class AudioValidationError(Exception):
    """Raised when uploaded audio fails MIME, magic-byte, path, or size verification."""

    def __init__(self, detail: str, *, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


@dataclass(frozen=True)
class SpeechCapabilityStatus:
    """Honest runtime speech capability declaration exposed to client rooms."""

    stt_provider: str
    tts_provider: str
    gemini_live_enabled: bool
    gemini_live_reason: str
    local_stt_installed: bool
    local_stt_reason: str
    browser_web_speech_client_supported: bool
    supported_languages: tuple[str, ...]
    vendor_cloud_disclosure: str
    max_audio_upload_bytes: int
    audio_retention_days: int


@runtime_checkable
class SpeechToTextGateway(Protocol):
    """Contract allowing seamless future swap to faster-whisper / whisper.cpp / cloud STT."""

    provider_name: str
    is_server_side_available: bool

    def unavailable_reason(self) -> str: ...

    async def transcribe_bytes(
        self, *, audio_bytes: bytes, mime_type: str, language: str
    ) -> str: ...


@runtime_checkable
class TextToSpeechGateway(Protocol):
    """Contract allowing seamless future swap to Piper / Edge / Gemini Live TTS."""

    provider_name: str
    is_server_side_available: bool

    def unavailable_reason(self) -> str: ...


class BrowserWebSpeechMetadataAdapter:
    """Active Phase 6 adapter pairing client Web Speech API + text fallback cleanly."""

    provider_name = "browser_web_speech"
    is_server_side_available = False

    def unavailable_reason(self) -> str:
        return (
            "Browser Web Speech runs client-side (Chrome/Edge SpeechRecognition + SpeechSynthesis) "
            "and gracefully falls back to typed turn input."
        )

    async def transcribe_bytes(self, *, audio_bytes: bytes, mime_type: str, language: str) -> str:
        _ = audio_bytes, mime_type, language
        raise AudioValidationError(
            "Server-side STT transcription is inactive; submit Web Speech transcript text or type "
            "directly.",
            status_code=503,
        )


class FasterWhisperDisabledAdapter:
    """Deferred local Whisper adapter documenting host RAM constraints transparently."""

    provider_name = "faster_whisper_disabled"
    is_server_side_available = False

    def unavailable_reason(self) -> str:
        return (
            "Local faster-whisper/whisper.cpp is deferred cleanly on CPU-only <=16GB RAM hosts "
            "to prevent OOM saturation; use Browser Web Speech API or Text Fallback."
        )

    async def transcribe_bytes(self, *, audio_bytes: bytes, mime_type: str, language: str) -> str:
        _ = audio_bytes, mime_type, language
        raise AudioValidationError(self.unavailable_reason(), status_code=503)


class AudioArtifactValidator:
    """Validates opt-in audio blobs (MIME, magic header, max bytes) & safe UUID storage paths."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @property
    def storage_root(self) -> Path:
        root = (Path(self._settings.upload_storage_dir).resolve() / "interview_audio").resolve()
        root.mkdir(parents=True, exist_ok=True)
        return root

    def normalize_mime(self, raw_mime: str | None) -> str:
        base = (raw_mime or "").split(";", 1)[0].strip().lower()
        return base

    def validate_audio_bytes(
        self, *, raw_bytes: bytes, content_type: str | None
    ) -> tuple[str, str]:
        if not raw_bytes:
            raise AudioValidationError("Audio payload cannot be empty.", status_code=400)
        if len(raw_bytes) > self._settings.interview_max_audio_upload_bytes:
            raise AudioValidationError(
                f"Audio upload exceeds maximum allowed size "
                f"({self._settings.interview_max_audio_upload_bytes // (1024 * 1024)} MB).",
                status_code=413,
            )

        mime = self.normalize_mime(content_type)
        if mime not in ALLOWED_AUDIO_MIME_TYPES:
            raise AudioValidationError(
                f"Unsupported audio MIME type '{mime or 'unknown'}'. Allowed: webm, ogg, wav, mp4.",
                status_code=400,
            )

        ext = _verify_audio_magic(raw_bytes, mime)
        return mime, ext

    def allocate_user_blob_path(self, *, user_id: uuid.UUID, ext: str) -> Path:
        user_dir = (self.storage_root / str(user_id)).resolve()
        user_dir.mkdir(parents=True, exist_ok=True)
        target = (user_dir / f"{uuid.uuid4().hex}{ext}").resolve()
        if not str(target).startswith(str(self.storage_root)):
            raise AudioValidationError("Invalid audio storage destination.", status_code=400)
        return target

    def safe_resolve_existing(self, *, user_id: uuid.UUID, stored_path: str) -> Path | None:
        user_root = (self.storage_root / str(user_id)).resolve()
        candidate = Path(stored_path).resolve()
        if not str(candidate).startswith(str(user_root)):
            return None
        return candidate


def _verify_audio_magic(raw_bytes: bytes, mime: str) -> str:
    head = raw_bytes[:16]
    if mime == "audio/webm":
        if not head.startswith(b"\x1a\x45\xdf\xa3"):
            raise AudioValidationError("Invalid WebM/EBML audio header.", status_code=400)
        return ".webm"
    if mime == "audio/ogg":
        if not head.startswith(b"OggS"):
            raise AudioValidationError("Invalid Ogg audio header.", status_code=400)
        return ".ogg"
    if mime in ("audio/wav", "audio/x-wav", "audio/wave"):
        if not (len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WAVE"):
            raise AudioValidationError("Invalid WAV/RIFF audio header.", status_code=400)
        return ".wav"
    if mime == "audio/mp4":
        if len(head) < 8 or b"ftyp" not in head[4:12]:
            raise AudioValidationError("Invalid MP4 audio container header.", status_code=400)
        return ".m4a"
    if mime == "audio/mpeg":
        if not (
            head.startswith(b"ID3")
            or (len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0)
        ):
            raise AudioValidationError("Invalid MP3/MPEG audio frame header.", status_code=400)
        return ".mp3"
    raise AudioValidationError("Unsupported audio container.", status_code=400)


def build_speech_status(settings: Settings) -> SpeechCapabilityStatus:
    """Return honest voice/speech configuration state without leaking keys."""
    return SpeechCapabilityStatus(
        stt_provider=settings.voice_stt_provider,
        tts_provider=settings.voice_tts_provider,
        gemini_live_enabled=settings.gemini_live_enabled,
        gemini_live_reason=(
            "Disabled by architecture plan: current Gemini key exposes 0 bidirectional Live models."
            if not settings.gemini_live_enabled
            else "Enabled"
        ),
        local_stt_installed=False,
        local_stt_reason=FasterWhisperDisabledAdapter().unavailable_reason(),
        browser_web_speech_client_supported=True,
        supported_languages=("en-US", "hi-IN", "ta-IN"),
        vendor_cloud_disclosure=(
            "Browser Web Speech API recognition in Chrome/Edge sends speech snippets to the "
            "browser vendor's cloud recognizer rather than executing locally on device."
        ),
        max_audio_upload_bytes=settings.interview_max_audio_upload_bytes,
        audio_retention_days=settings.interview_audio_retention_days,
    )
