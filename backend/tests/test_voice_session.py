"""Tests for Phase 6C Modular Voice Gateways, WebSocket VoiceSessionManager & Opt-In Audio."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from app.adapters.speech import (
    BrowserWebSpeechMetadataAdapter,
    FasterWhisperDisabledAdapter,
    SpeechToTextGateway,
)
from app.ai.gateway import AIGateway
from app.core.config import Settings
from app.core.db import get_db_session
from app.modules.interviews.voice_manager import VoiceSessionManager
from fastapi import WebSocketDisconnect
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


class _FakeWebSocket:
    """In-memory WebSocket transport double for testing VoiceSessionManager deterministically."""

    def __init__(
        self,
        *,
        incoming: list[dict[str, Any]],
        query_params: dict[str, str] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self._incoming = list(incoming)
        self.query_params = query_params or {}
        self.headers = headers or {}
        self.accepted = False
        self.closed_code: int | None = None
        self.closed_reason: str | None = None
        self.sent: list[dict[str, Any]] = []

    async def accept(self) -> None:
        self.accepted = True

    async def close(self, code: int = 1000, reason: str | None = None) -> None:
        self.closed_code = code
        self.closed_reason = reason

    async def send_json(self, payload: dict[str, Any]) -> None:
        self.sent.append(payload)

    async def receive_json(self) -> dict[str, Any]:
        if not self._incoming:
            raise WebSocketDisconnect(code=1000)
        return self._incoming.pop(0)


async def _register(client: AsyncClient, email: str) -> tuple[str, dict[str, str]]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword!123",
            "full_name": "Voice Candidate",
            "persona": "student",
        },
    )
    assert resp.status_code == 201, resp.text
    token = str(resp.json()["access_token"])
    return token, {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_voice_status_and_gateway_contracts(client: AsyncClient) -> None:
    assert isinstance(BrowserWebSpeechMetadataAdapter(), SpeechToTextGateway)
    assert isinstance(FasterWhisperDisabledAdapter(), SpeechToTextGateway)
    assert BrowserWebSpeechMetadataAdapter().is_server_side_available is False
    assert FasterWhisperDisabledAdapter().is_server_side_available is False

    _tok, headers = await _register(client, "voice-status@example.com")
    resp = await client.get("/api/v1/interviews/voice/status", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["stt_provider"] == "browser_web_speech"
    assert data["gemini_live_enabled"] is False
    assert data["local_stt_installed"] is False
    assert "cloud" in data["vendor_cloud_disclosure"].lower()
    assert data["user_consents"]["voice_audio_recording"] is False
    assert data["user_consents"]["microphone_speech"] is False


@pytest.mark.asyncio
async def test_websocket_auth_idor_turn_and_tts_interrupt(
    client: AsyncClient,
    test_settings: Settings,
) -> None:
    token_a, headers_a = await _register(client, "ws-user-a@example.com")
    token_b, _headers_b = await _register(client, "ws-user-b@example.com")

    sess_res = await client.post(
        "/api/v1/interviews/sessions",
        headers=headers_a,
        json={
            "interview_type": "technical",
            "mode": "voice",
            "question_count": 3,
            "categories": ["python"],
        },
    )
    assert sess_res.status_code == 201
    sess_id = uuid.UUID(sess_res.json()["id"])

    app = client._transport.app  # type: ignore[attr-defined]
    db_gen_fn = app.dependency_overrides[get_db_session]
    gen: AsyncIterator[AsyncSession] = db_gen_fn()
    db_sess = await anext(gen)
    try:
        mgr = VoiceSessionManager()
        ai_gw = AIGateway(test_settings)

        # 1. Missing token -> 4401
        ws_no_auth = _FakeWebSocket(incoming=[])
        await mgr.handle_connection(
            websocket=ws_no_auth,  # type: ignore[arg-type]
            session_id=sess_id,
            db=db_sess,
            settings=test_settings,
            ai_gateway=ai_gw,
        )
        assert ws_no_auth.accepted is False
        assert ws_no_auth.closed_code == 4401

        # 2. User B tries connecting to User A's session -> 4404 IDOR defense
        ws_other = _FakeWebSocket(incoming=[], query_params={"token": token_b})
        await mgr.handle_connection(
            websocket=ws_other,  # type: ignore[arg-type]
            session_id=sess_id,
            db=db_sess,
            settings=test_settings,
            ai_gateway=ai_gw,
        )
        assert ws_other.accepted is False
        assert ws_other.closed_code == 4404

        # 3. Valid owner connects, receives session.sync, pings, interrupts TTS, submits turn
        ws_ok = _FakeWebSocket(
            incoming=[
                {"type": "ping"},
                {"type": "interrupt_tts", "turn_index": 1},
                {
                    "type": "submit_turn",
                    "payload": {
                        "answer_text": "Object identity stays constant while mutable lists mutate.",
                        "answer_source": "web_speech_edited",
                        "client_turn_id": "ws-turn-1",
                        "duration_seconds": 8.0,
                        "transcript_edited": True,
                    },
                },
            ],
            headers={"authorization": f"Bearer {token_a}"},
        )
        await mgr.handle_connection(
            websocket=ws_ok,  # type: ignore[arg-type]
            session_id=sess_id,
            db=db_sess,
            settings=test_settings,
            ai_gateway=ai_gw,
        )
        assert ws_ok.accepted is True
        assert mgr.active_count(sess_id) == 0  # cleaned up cleanly on disconnect
        types = [msg["type"] for msg in ws_ok.sent]
        assert types == ["session.sync", "pong", "tts.interrupted", "turn.result"]
        turn_res = ws_ok.sent[3]["data"]
        assert turn_res["submitted_turn"]["answer_source"] == "web_speech_edited"
        assert len(turn_res["session"]["turns"]) == 2
    finally:
        await gen.aclose()


@pytest.mark.asyncio
async def test_opt_in_audio_upload_consent_size_magic_and_delete(
    client: AsyncClient,
    test_settings: Settings,
) -> None:
    _tok_a, headers_a = await _register(client, "audio-a@example.com")
    _tok_b, headers_b = await _register(client, "audio-b@example.com")

    # Session created with record_audio_opt_in=True while consent OFF -> stays False
    sess_no_consent = (
        await client.post(
            "/api/v1/interviews/sessions",
            headers=headers_a,
            json={
                "interview_type": "hr",
                "mode": "voice",
                "record_audio_opt_in": True,
                "question_count": 2,
            },
        )
    ).json()
    assert sess_no_consent["record_audio_opt_in"] is False

    valid_webm = b"\x1a\x45\xdf\xa3" + b"\x00" * 128

    # Upload rejected cleanly when voice_audio_recording consent is OFF
    blocked_consent = await client.post(
        f"/api/v1/interviews/sessions/{sess_no_consent['id']}/audio",
        headers=headers_a,
        files={"file": ("clip.webm", valid_webm, "audio/webm")},
    )
    assert blocked_consent.status_code == 403

    # Grant consent, still blocked on session created with opt-in disabled
    await client.put(
        "/api/v1/privacy/consents",
        headers=headers_a,
        json={"consent_type": "voice_audio_recording", "granted": True},
    )
    blocked_session = await client.post(
        f"/api/v1/interviews/sessions/{sess_no_consent['id']}/audio",
        headers=headers_a,
        files={"file": ("clip.webm", valid_webm, "audio/webm")},
    )
    assert blocked_session.status_code == 403

    await client.post(
        f"/api/v1/interviews/sessions/{sess_no_consent['id']}/cancel", headers=headers_a
    )

    # Create session with explicit session opt-in + consent ON
    sess_opt_in = (
        await client.post(
            "/api/v1/interviews/sessions",
            headers=headers_a,
            json={
                "interview_type": "hr",
                "mode": "voice",
                "record_audio_opt_in": True,
                "question_count": 2,
            },
        )
    ).json()
    assert sess_opt_in["record_audio_opt_in"] is True
    sid = sess_opt_in["id"]

    # Bad magic header rejected (400)
    bad_magic = await client.post(
        f"/api/v1/interviews/sessions/{sid}/audio",
        headers=headers_a,
        files={"file": ("fake.webm", b"NOT_WEBM_DATA", "audio/webm")},
    )
    assert bad_magic.status_code == 400

    # Unsupported MIME rejected (400)
    bad_mime = await client.post(
        f"/api/v1/interviews/sessions/{sid}/audio",
        headers=headers_a,
        files={"file": ("script.exe", valid_webm, "application/x-msdownload")},
    )
    assert bad_mime.status_code == 400

    # Valid WebM upload succeeds (201)
    up_ok = await client.post(
        f"/api/v1/interviews/sessions/{sid}/audio",
        headers=headers_a,
        files={"file": ("answer.webm", valid_webm, "audio/webm;codecs=opus")},
        data={"duration_seconds": "6.5"},
    )
    assert up_ok.status_code == 201
    art_id = up_ok.json()["id"]
    assert up_ok.json()["mime_type"] == "audio/webm"

    audio_dir = Path(test_settings.upload_storage_dir) / "interview_audio"
    stored_files = list(audio_dir.rglob("*.webm"))
    assert len(stored_files) == 1

    # User B blocked from listing or deleting User A's audio (404)
    assert (
        await client.get(f"/api/v1/interviews/sessions/{sid}/audio", headers=headers_b)
    ).status_code == 404
    assert (
        await client.delete(f"/api/v1/interviews/sessions/{sid}/audio/{art_id}", headers=headers_b)
    ).status_code == 404

    # Delete removes underlying blob from disk cleanly
    del_res = await client.delete(
        f"/api/v1/interviews/sessions/{sid}/audio/{art_id}", headers=headers_a
    )
    assert del_res.status_code == 204
    assert list(audio_dir.rglob("*.webm")) == []
    assert (
        await client.get(f"/api/v1/interviews/sessions/{sid}/audio", headers=headers_a)
    ).json() == []

    # Oversized upload fails with 413 cleanly
    too_big = b"\x1a\x45\xdf\xa3" + b"\x00" * (test_settings.interview_max_audio_upload_bytes + 5)
    oversized_res = await client.post(
        f"/api/v1/interviews/sessions/{sid}/audio",
        headers=headers_a,
        files={"file": ("huge.webm", too_big, "audio/webm")},
    )
    assert oversized_res.status_code == 413
