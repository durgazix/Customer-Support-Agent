import base64
import logging
import uuid
from typing import Any

import httpx
from fastapi import APIRouter, File, Form, UploadFile

from app.agents.conversational_agent import process_conversation
from app.config import get_settings
from app.models.schemas import VoiceChatResponse
from app.tools.agent_tools import send_voice_response

logger = logging.getLogger(__name__)
router = APIRouter(tags=["voice"])


async def speech_to_text(audio_bytes: bytes, filename: str = "audio.webm") -> str:
    settings = get_settings()
    if not settings.groq_api_key:
        logger.warning("GROQ_API_KEY not set — STT unavailable")
        return ""

    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    headers = {"Authorization": f"Bearer {settings.groq_api_key}"}

    content_type = "audio/webm"
    if filename.endswith(".wav"):
        content_type = "audio/wav"
    elif filename.endswith(".mp4") or filename.endswith(".m4a"):
        content_type = "audio/mp4"

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            files = {"file": (filename, audio_bytes, content_type)}
            data = {"model": "whisper-large-v3", "response_format": "text", "language": "en"}
            response = await client.post(url, headers=headers, files=files, data=data)
            response.raise_for_status()
            text = response.text.strip()
            if not text:
                return ""
            return text
    except Exception as e:
        logger.error("STT failed: %s", e)
        return ""


async def _tts_for_response(response_text: str) -> str | None:
    audio_content = await send_voice_response(response_text)
    if not audio_content:
        return None
    return base64.b64encode(audio_content).decode()


def _voice_payload(result: dict[str, Any], transcript: str, audio_b64: str | None) -> VoiceChatResponse:
    return VoiceChatResponse(
        session_id=result["session_id"],
        transcript=transcript,
        response=result["response"],
        audio_base64=audio_b64,
        decision=result.get("decision"),
        reasoning_logs=result.get("reasoning_logs", []),
        phase=result.get("phase"),
        refund_status=result.get("refund_status"),
    )


@router.post("/voice-speak", response_model=VoiceChatResponse)
async def voice_speak(
    order_id: str = Form(...),
    message: str = Form(...),
    session_id: str = Form(None),
):
    """Agent reply with TTS only (greeting, post-upload confirmation, no microphone input)."""
    result = await process_conversation(
        order_id=order_id,
        user_message=message,
        session_id=session_id or str(uuid.uuid4()),
        channel="voice",
    )
    audio_b64 = await _tts_for_response(result["response"])
    return _voice_payload(result, message, audio_b64)


@router.post("/voice-chat", response_model=VoiceChatResponse)
async def voice_chat(
    order_id: str = Form(...),
    session_id: str = Form(None),
    audio: UploadFile = File(...),
):
    """Full voice pipeline: STT → conversational agent → TTS."""
    audio_bytes = await audio.read()
    transcript = await speech_to_text(audio_bytes, audio.filename or "recording.webm")

    if not transcript:
        fallback = (
            "I didn't catch that. Could you please speak again and describe your issue clearly?"
        )
        audio_b64 = await _tts_for_response(fallback)
        sid = session_id or str(uuid.uuid4())
        return VoiceChatResponse(
            session_id=sid,
            transcript="",
            response=fallback,
            audio_base64=audio_b64,
            reasoning_logs=["STT Failed - No Transcript"],
            phase="listening",
        )

    result = await process_conversation(
        order_id=order_id,
        user_message=transcript,
        session_id=session_id or str(uuid.uuid4()),
        channel="voice",
    )

    audio_b64 = await _tts_for_response(result["response"])
    return _voice_payload(result, transcript, audio_b64)
