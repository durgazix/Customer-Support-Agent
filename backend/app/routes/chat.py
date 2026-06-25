import base64

from fastapi import APIRouter

from app.agents.conversational_agent import process_conversation
from app.models.schemas import ChatRequest, ChatResponse
from app.tools.agent_tools import send_voice_response

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    result = await process_conversation(
        order_id=request.order_id,
        user_message=request.message,
        session_id=request.session_id,
        channel="text",
    )

    audio_b64 = None
    if request.with_tts:
        audio = await send_voice_response(result["response"])
        if audio:
            audio_b64 = base64.b64encode(audio).decode()

    return ChatResponse(
        session_id=result["session_id"],
        response=result["response"],
        decision=result.get("decision"),
        reasoning_logs=result.get("reasoning_logs", []),
        refund_status=result.get("refund_status"),
        phase=result.get("phase"),
        audio_base64=audio_b64,
    )
