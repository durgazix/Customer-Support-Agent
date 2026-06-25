from fastapi import APIRouter, Depends

from app.database.mongodb import get_db
from app.models.schemas import DashboardStats
from app.routes.auth import require_admin

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/stats", response_model=DashboardStats)
async def dashboard_stats(_admin: dict = Depends(require_admin)):
    db = get_db()
    total = await db.refunds.count_documents({})
    approved = await db.refunds.count_documents({"status": "approved"})
    denied = await db.refunds.count_documents({"status": "denied"})
    pending = await db.refunds.count_documents({"status": "pending"})

    rate = (approved / total * 100) if total > 0 else 0.0

    return DashboardStats(
        total_requests=total,
        approved=approved,
        denied=denied,
        pending=pending,
        approval_rate=round(rate, 1),
    )


@router.get("/logs")
async def get_logs(limit: int = 50, order_id: str | None = None, _admin: dict = Depends(require_admin)):
    db = get_db()
    query = {"order_id": order_id} if order_id else {}
    cursor = db.agent_logs.find(query).sort("timestamp", -1).limit(limit)

    logs = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        if doc.get("timestamp"):
            doc["timestamp"] = doc["timestamp"].isoformat()
        logs.append(doc)
    return logs
