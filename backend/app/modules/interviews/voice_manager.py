"""Authenticated FastAPI WebSocket VoiceSessionManager & Consent-Gated Audio Service."""

from __future__ import annotations

import contextlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import UploadFile, WebSocket, WebSocketDisconnect, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.speech.gateway import (
    AudioArtifactValidator,
    AudioValidationError,
    build_speech_status,
)
from app.ai.gateway import AIGateway
from app.core.config import Settings
from app.core.exceptions import AppError, ForbiddenError, NotFoundError, UnauthorizedError
from app.core.security import decode_access_token
from app.modules.auth.repository import AuthRepository
from app.modules.interviews.engine import InterviewEngine, serialize_session
from app.modules.interviews.models import AudioArtifact, InterviewSessionEvent
from app.modules.interviews.repository import InterviewSessionRepository
from app.modules.interviews.schemas import SessionTurnSubmitRequest


class VoiceSessionManager:
    """Tracks active WebSocket interview rooms safely without cross-user sharing."""

    def __init__(self) -> None:
        self._active: dict[tuple[uuid.UUID, uuid.UUID], set[WebSocket]] = {}

    def active_count(self, session_id: uuid.UUID) -> int:
        return sum(len(conns) for (_uid, sid), conns in self._active.items() if sid == session_id)

    async def handle_connection(
        self,
        *,
        websocket: WebSocket,
        session_id: uuid.UUID,
        db: AsyncSession,
        settings: Settings,
        ai_gateway: AIGateway,
    ) -> None:
        token = _extract_ws_token(websocket)
        if not token:
            await websocket.close(code=4401, reason="Missing authentication token.")
            return

        try:
            user_id = decode_access_token(token=token, settings=settings)
        except UnauthorizedError:
            await websocket.close(code=4401, reason="Invalid or expired access token.")
            return

        user = await AuthRepository(db).get_user_by_id(user_id)
        if user is None or not user.is_active:
            await websocket.close(code=4401, reason="Inactive user account.")
            return

        repo = InterviewSessionRepository(db)
        sess_row = await repo.get_session(user_id=user.id, session_id=session_id)
        if sess_row is None:
            await websocket.close(code=4404, reason="Interview session not found.")
            return

        await websocket.accept()
        room_key = (user.id, session_id)
        self._active.setdefault(room_key, set()).add(websocket)

        speech_status = build_speech_status(settings)
        engine = InterviewEngine(db, settings, ai_gateway)
        try:
            await websocket.send_json(
                {
                    "type": "session.sync",
                    "session": serialize_session(sess_row).model_dump(mode="json"),
                    "speech_status": {
                        "stt_provider": speech_status.stt_provider,
                        "tts_provider": speech_status.tts_provider,
                        "gemini_live_enabled": speech_status.gemini_live_enabled,
                        "local_stt_installed": speech_status.local_stt_installed,
                    },
                }
            )
            while True:
                data = await websocket.receive_json()
                if not isinstance(data, dict):
                    await websocket.send_json(
                        {"type": "error", "detail": "Message must be a JSON object."}
                    )
                    continue
                await self._dispatch_message(
                    websocket=websocket,
                    user_id=user.id,
                    session_id=session_id,
                    message=data,
                    db=db,
                    engine=engine,
                    repo=repo,
                )
        except WebSocketDisconnect:
            pass
        finally:
            conns = self._active.get(room_key)
            if conns is not None:
                conns.discard(websocket)
                if not conns:
                    self._active.pop(room_key, None)

    async def _dispatch_message(
        self,
        *,
        websocket: WebSocket,
        user_id: uuid.UUID,
        session_id: uuid.UUID,
        message: dict[str, Any],
        db: AsyncSession,
        engine: InterviewEngine,
        repo: InterviewSessionRepository,
    ) -> None:
        msg_type = str(message.get("type") or "").strip().lower()
        if msg_type == "ping":
            await websocket.send_json({"type": "pong"})
            return

        if msg_type == "interrupt_tts":
            await repo.add_event(
                InterviewSessionEvent(
                    session_id=session_id,
                    user_id=user_id,
                    event_type="tts_interrupted",
                    payload_json={"turn_index": int(message.get("turn_index") or 0)},
                )
            )
            await db.commit()
            await websocket.send_json({"type": "tts.interrupted", "ok": True})
            return

        if msg_type == "pause":
            try:
                elapsed = message.get("elapsed_seconds")
                out = await engine.pause_session(
                    user_id=user_id,
                    session_id=session_id,
                    elapsed_seconds=int(elapsed) if elapsed is not None else None,
                )
                await db.commit()
                await websocket.send_json(
                    {"type": "session.sync", "session": out.model_dump(mode="json")}
                )
            except AppError as exc:
                await db.rollback()
                await websocket.send_json(
                    {"type": "error", "status": exc.status_code, "detail": exc.detail}
                )
            return

        if msg_type == "resume":
            try:
                out = await engine.resume_session(user_id=user_id, session_id=session_id)
                await db.commit()
                await websocket.send_json(
                    {"type": "session.sync", "session": out.model_dump(mode="json")}
                )
            except AppError as exc:
                await db.rollback()
                await websocket.send_json(
                    {"type": "error", "status": exc.status_code, "detail": exc.detail}
                )
            return

        if msg_type == "submit_turn":
            raw_payload = message.get("payload")
            if not isinstance(raw_payload, dict):
                await websocket.send_json(
                    {"type": "error", "status": 422, "detail": "Missing 'payload' object."}
                )
                return
            try:
                dto = SessionTurnSubmitRequest.model_validate(raw_payload)
                result = await engine.submit_turn(
                    user_id=user_id, session_id=session_id, payload=dto
                )
                await db.commit()
                await websocket.send_json(
                    {"type": "turn.result", "data": result.model_dump(mode="json")}
                )
            except AppError as exc:
                await db.rollback()
                await websocket.send_json(
                    {"type": "error", "status": exc.status_code, "detail": exc.detail}
                )
            except Exception as exc:
                await db.rollback()
                await websocket.send_json(
                    {"type": "error", "status": 422, "detail": f"Invalid turn payload: {exc}"}
                )
            return

        await websocket.send_json(
            {"type": "error", "status": 400, "detail": f"Unsupported WS message '{msg_type}'."}
        )


def _extract_ws_token(websocket: WebSocket) -> str:
    q_token = str(websocket.query_params.get("token") or "").strip()
    if q_token:
        return q_token
    auth_hdr = str(websocket.headers.get("authorization") or "").strip()
    if auth_hdr.lower().startswith("bearer "):
        return auth_hdr[7:].strip()
    return ""


async def store_opt_in_audio_artifact(
    *,
    db: AsyncSession,
    settings: Settings,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    file: UploadFile,
    turn_id: uuid.UUID | None = None,
    duration_seconds: float | None = None,
) -> AudioArtifact:
    """Persist opt-in voice clip only when consent and session opt-in are explicitly granted."""
    consents = {c.consent_type: c.granted for c in await AuthRepository(db).list_consents(user_id)}
    if not consents.get("voice_audio_recording", False):
        raise ForbiddenError(
            "Explicit 'voice_audio_recording' privacy consent is disabled. Enable it in "
            "Settings before uploading or saving interview audio recordings."
        )

    repo = InterviewSessionRepository(db)
    sess_row = await repo.get_session(user_id=user_id, session_id=session_id)
    if sess_row is None:
        raise NotFoundError("Interview session not found.")
    if not sess_row.record_audio_opt_in:
        raise ForbiddenError(
            "Audio recording opt-in is disabled for this session. Enable 'record_audio_opt_in' "
            "explicitly to store clips."
        )
    if turn_id is not None:
        turn_row = await repo.get_turn(user_id=user_id, session_id=session_id, turn_id=turn_id)
        if turn_row is None:
            raise NotFoundError("Target interview turn not found.")

    validator = AudioArtifactValidator(settings)
    max_bytes = settings.interview_max_audio_upload_bytes
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise AppError(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                title="Audio Too Large",
                detail=f"Audio upload exceeds {max_bytes // (1024 * 1024)} MB limit.",
            )
        chunks.append(chunk)
    raw_bytes = b"".join(chunks)

    try:
        mime, ext = validator.validate_audio_bytes(
            raw_bytes=raw_bytes, content_type=file.content_type
        )
    except AudioValidationError as exc:
        raise AppError(
            status_code=exc.status_code,
            title="Invalid Audio Upload",
            detail=exc.detail,
        ) from exc

    blob_path = validator.allocate_user_blob_path(user_id=user_id, ext=ext)
    blob_path.write_bytes(raw_bytes)

    now = datetime.now(UTC)
    artifact = AudioArtifact(
        session_id=session_id,
        turn_id=turn_id,
        user_id=user_id,
        storage_path=str(blob_path),
        mime_type=mime,
        byte_size=len(raw_bytes),
        duration_seconds=duration_seconds,
        retention_expires_at=now + timedelta(days=settings.interview_audio_retention_days),
    )
    db.add(artifact)
    await db.flush()
    await repo.add_event(
        InterviewSessionEvent(
            session_id=session_id,
            user_id=user_id,
            turn_id=turn_id,
            event_type="audio_artifact_stored",
            payload_json={"artifact_id": str(artifact.id), "byte_size": len(raw_bytes)},
        )
    )
    return artifact


async def delete_audio_artifact(
    *,
    db: AsyncSession,
    settings: Settings,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    artifact_id: uuid.UUID,
) -> None:
    """Soft-mark and delete underlying disk blob owned strictly by current_user."""
    row = await db.scalar(
        select(AudioArtifact).where(
            AudioArtifact.id == artifact_id,
            AudioArtifact.session_id == session_id,
            AudioArtifact.user_id == user_id,
            AudioArtifact.deleted_at.is_(None),
        )
    )
    if row is None:
        raise NotFoundError("Audio artifact not found.")
    validator = AudioArtifactValidator(settings)
    path = validator.safe_resolve_existing(user_id=user_id, stored_path=row.storage_path)
    if path is not None and path.exists():
        with contextlib.suppress(OSError):
            path.unlink()
    row.deleted_at = datetime.now(UTC)
    await db.flush()


async def purge_all_user_audio(*, db: AsyncSession, settings: Settings, user_id: uuid.UUID) -> int:
    """Permanently delete all stored opt-in audio files owned by user_id."""
    rows = list(
        (
            await db.scalars(
                select(AudioArtifact).where(
                    AudioArtifact.user_id == user_id,
                    AudioArtifact.deleted_at.is_(None),
                )
            )
        ).all()
    )
    validator = AudioArtifactValidator(settings)
    now = datetime.now(UTC)
    removed = 0
    for row in rows:
        path = validator.safe_resolve_existing(user_id=user_id, stored_path=row.storage_path)
        if path is not None and path.exists():
            with contextlib.suppress(OSError):
                path.unlink()
        row.deleted_at = now
        removed += 1
    await db.flush()
    return removed
