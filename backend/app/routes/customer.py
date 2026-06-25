from fastapi import APIRouter

from app.database.mongodb import get_db

router = APIRouter(tags=["customers"])


@router.get("/customer/{order_id}")
async def get_customer(order_id: str):
    db = get_db()
    customer = await db.customers.find_one({"order_id": order_id})
    if not customer:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Customer not found")

    customer.pop("_id", None)
    return customer
