from datetime import datetime

from app.database.mongodb import get_db
from app.database.seed_data import CUSTOMERS
from app.rag.chroma_store import get_policy_store

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


async def seed_database() -> None:
    db = get_db()

    existing = await db.customers.count_documents({})
    if existing == 0:
        await db.customers.insert_many(CUSTOMERS)
        logger.info("Seeded %d customer profiles", len(CUSTOMERS))
    else:
        logger.info("Customers already seeded (%d records)", existing)

    refund_count = await db.refunds.count_documents({})
    if refund_count == 0:
        for c in CUSTOMERS:
            if c.get("refund_request", {}).get("requested"):
                await db.refunds.insert_one(
                    {
                        "order_id": c["order_id"],
                        "customer_id": c["customer_id"],
                        "customer_name": c["name"],
                        "reason": c["refund_request"]["reason"],
                        "status": "pending",
                        "evidence_files": [],
                        "reasoning_logs": [],
                        "created_at": datetime.utcnow(),
                        "updated_at": datetime.utcnow(),
                    }
                )
        logger.info("Seeded pending refund requests")

    policy_dir = Path(__file__).resolve().parents[2] / "data" / "policies"
    store = get_policy_store()
    store.initialize_from_directory(str(policy_dir))
    logger.info("Policy documents indexed in ChromaDB")
