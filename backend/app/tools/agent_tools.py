import logging
from datetime import datetime
from typing import Any, Optional

from app.config import get_settings
from app.database.mongodb import get_db
from app.rag.chroma_store import get_policy_store
from app.websocket.log_manager import broadcast_log

logger = logging.getLogger(__name__)


async def get_customer(order_id: str) -> Optional[dict[str, Any]]:
    db = get_db()
    customer = await db.customers.find_one({"order_id": order_id})
    if customer:
        customer.pop("_id", None)
    return customer


async def get_order(order_id: str) -> Optional[dict[str, Any]]:
    db = get_db()
    order = await db.customers.find_one({"order_id": order_id})
    if order:
        order.pop("_id", None)
        return {
            "order_id": order.get("order_id"),
            "product": order.get("product"),
            "price": order.get("price"),
            "purchase_date": order.get("purchase_date"),
            "delivery_date": order.get("delivery_date"),
            "status": order.get("status"),
            "is_digital": order.get("is_digital", False),
        }
    return None


def retrieve_policy(query: str) -> str:
    store = get_policy_store()
    return store.get_context_string(query)


def calculate_days_since_delivery(delivery_date: str) -> int:
    try:
        delivery = datetime.strptime(delivery_date, "%Y-%m-%d")
        return (datetime.utcnow() - delivery).days
    except ValueError:
        return -1


async def verify_uploaded_evidence(order_id: str) -> bool:
    db = get_db()
    customer = await db.customers.find_one({"order_id": order_id})
    if not customer:
        return False

    refund_req = customer.get("refund_request", {})
    if refund_req.get("evidence_uploaded"):
        return True

    evidence_count = await db.evidence.count_documents({"order_id": order_id})
    return evidence_count > 0


async def approve_refund(order_id: str, explanation: str, logs: list[str]) -> dict:
    db = get_db()
    customer = await db.customers.find_one({"order_id": order_id})
    if not customer:
        return {"success": False, "message": "Order not found"}

    record = {
        "order_id": order_id,
        "customer_id": customer.get("customer_id"),
        "customer_name": customer.get("name"),
        "reason": customer.get("refund_request", {}).get("reason", "Unknown"),
        "status": "approved",
        "decision_explanation": explanation,
        "reasoning_logs": logs,
        "updated_at": datetime.utcnow(),
    }

    existing = await db.refunds.find_one({"order_id": order_id})
    if existing:
        await db.refunds.update_one({"order_id": order_id}, {"$set": record})
    else:
        record["created_at"] = datetime.utcnow()
        record["evidence_files"] = []
        await db.refunds.insert_one(record)

    await db.customers.update_one(
        {"order_id": order_id},
        {"$set": {"refund_request.status": "approved"}},
    )
    return {"success": True, "status": "approved"}


async def deny_refund(order_id: str, explanation: str, logs: list[str]) -> dict:
    db = get_db()
    customer = await db.customers.find_one({"order_id": order_id})
    if not customer:
        return {"success": False, "message": "Order not found"}

    record = {
        "order_id": order_id,
        "customer_id": customer.get("customer_id"),
        "customer_name": customer.get("name"),
        "reason": customer.get("refund_request", {}).get("reason", "Unknown"),
        "status": "denied",
        "decision_explanation": explanation,
        "reasoning_logs": logs,
        "updated_at": datetime.utcnow(),
    }

    existing = await db.refunds.find_one({"order_id": order_id})
    if existing:
        await db.refunds.update_one({"order_id": order_id}, {"$set": record})
    else:
        record["created_at"] = datetime.utcnow()
        record["evidence_files"] = []
        await db.refunds.insert_one(record)

    await db.customers.update_one(
        {"order_id": order_id},
        {"$set": {"refund_request.status": "denied"}},
    )
    return {"success": True, "status": "denied"}


async def save_agent_logs(order_id: str, session_id: str, logs: list[str]) -> None:
    db = get_db()
    for step in logs:
        entry = {
            "order_id": order_id,
            "session_id": session_id,
            "step": step,
            "timestamp": datetime.utcnow(),
        }
        await db.agent_logs.insert_one(entry)
        await broadcast_log(entry)


async def store_decision(
    order_id: str,
    session_id: str,
    decision: str,
    explanation: str,
    logs: list[str],
) -> None:
    db = get_db()
    await db.decisions.insert_one(
        {
            "order_id": order_id,
            "session_id": session_id,
            "decision": decision,
            "explanation": explanation,
            "reasoning_logs": logs,
            "timestamp": datetime.utcnow(),
        }
    )


async def send_voice_response(text: str) -> Optional[bytes]:
    """Generate TTS audio via ElevenLabs."""
    import httpx

    settings = get_settings()
    if not settings.elevenlabs_api_key:
        logger.warning("ElevenLabs API key not configured")
        return None

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{settings.elevenlabs_voice_id}"
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": settings.elevenlabs_api_key,
    }
    payload = {
        "text": text[:2500],
        "model_id": "eleven_turbo_v2_5",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.content
    except Exception as e:
        logger.error("ElevenLabs TTS failed: %s", e)
        return None
