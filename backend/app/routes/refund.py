from datetime import datetime

from fastapi import APIRouter

from app.database.mongodb import get_db
from app.models.schemas import RefundRequestCreate

router = APIRouter(tags=["refunds"])


@router.post("/refund-request")
async def create_refund_request(request: RefundRequestCreate):
    db = get_db()
    customer = await db.customers.find_one({"order_id": request.order_id})
    if not customer:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Order not found")

    refund_update = {
        "refund_request.requested": True,
        "refund_request.reason": request.reason,
        "refund_request.request_date": datetime.utcnow().strftime("%Y-%m-%d"),
        "refund_request.description": request.description,
    }
    await db.customers.update_one({"order_id": request.order_id}, {"$set": refund_update})

    record = {
        "order_id": request.order_id,
        "customer_id": customer.get("customer_id"),
        "customer_name": customer.get("name"),
        "reason": request.reason,
        "description": request.description,
        "status": "pending",
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "evidence_files": [],
        "reasoning_logs": [],
    }

    existing = await db.refunds.find_one({"order_id": request.order_id})
    if existing:
        await db.refunds.update_one({"order_id": request.order_id}, {"$set": record})
    else:
        await db.refunds.insert_one(record)

    return {"message": "Refund request submitted", "order_id": request.order_id, "status": "pending"}


@router.get("/refunds")
async def list_refunds(status: str | None = None, search: str | None = None):
    db = get_db()
    query: dict = {}
    if status:
        query["status"] = status
    if search:
        query["$or"] = [
            {"order_id": {"$regex": search, "$options": "i"}},
            {"customer_name": {"$regex": search, "$options": "i"}},
            {"customer_id": {"$regex": search, "$options": "i"}},
        ]

    cursor = db.refunds.find(query).sort("created_at", -1)
    refunds = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        if doc.get("created_at"):
            doc["created_at"] = doc["created_at"].isoformat()
        if doc.get("updated_at"):
            doc["updated_at"] = doc["updated_at"].isoformat()
        refunds.append(doc)
    return refunds
