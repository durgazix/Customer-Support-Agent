import uuid
from datetime import datetime
from typing import Any, Optional

from app.database.mongodb import get_db

REASON_KEYWORDS = {
    "Damaged Product": ["damage", "damaged", "broken", "cracked", "smashed", "dent", "torn"],
    "Wrong Product": ["wrong", "incorrect", "different item", "not what i ordered"],
    "Missing Item": ["missing", "not in box", "empty package", "didn't receive"],
    "Defective Product": ["defective", "not working", "malfunction", "faulty", "dead on arrival", "doa"],
    "Late Delivery": ["late", "delayed", "never arrived on time", " took too long"],
    "Changed Mind": ["changed mind", "don't want", "no longer need", "buyer's remorse"],
}


async def get_session(order_id: str, session_id: str) -> Optional[dict[str, Any]]:
    db = get_db()
    doc = await db.conversations.find_one({"session_id": session_id, "order_id": order_id})
    if doc:
        doc.pop("_id", None)
    return doc


async def create_session(order_id: str, session_id: Optional[str] = None) -> dict[str, Any]:
    sid = session_id or str(uuid.uuid4())
    session = {
        "session_id": sid,
        "order_id": order_id,
        "phase": "greeting",
        "messages": [],
        "steps_done": [],
        "customer": None,
        "refund_reason": None,
        "policy_context": "",
        "eligibility": None,
        "evidence_valid": False,
        "decision": None,
        "refund_status": None,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    db = get_db()
    await db.conversations.insert_one({**session})
    return session


async def get_or_create_session(order_id: str, session_id: Optional[str] = None) -> dict[str, Any]:
    if session_id:
        existing = await get_session(order_id, session_id)
        if existing:
            return existing
    return await create_session(order_id, session_id)


async def save_session(session: dict[str, Any]) -> None:
    session["updated_at"] = datetime.utcnow()
    db = get_db()
    await db.conversations.update_one(
        {"session_id": session["session_id"]},
        {"$set": session},
        upsert=True,
    )
