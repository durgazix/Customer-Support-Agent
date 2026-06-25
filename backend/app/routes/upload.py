import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, File, Form, UploadFile

from app.config import get_settings
from app.database.mongodb import get_db

router = APIRouter(tags=["upload"])


@router.post("/upload-evidence")
async def upload_evidence(
    order_id: str = Form(...),
    session_id: str = Form(None),
    files: list[UploadFile] = File(...),
):
    settings = get_settings()
    upload_dir = Path(settings.upload_dir) / order_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    db = get_db()
    customer = await db.customers.find_one({"order_id": order_id})
    if not customer:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Order not found")

    saved_files: list[str] = []
    for file in files:
        ext = Path(file.filename or "file").suffix or ".bin"
        filename = f"{uuid.uuid4().hex}{ext}"
        filepath = upload_dir / filename

        async with aiofiles.open(filepath, "wb") as f:
            content = await file.read()
            await f.write(content)

        saved_files.append(str(filepath))

        await db.evidence.insert_one(
            {
                "order_id": order_id,
                "filename": file.filename,
                "stored_path": str(filepath),
                "content_type": file.content_type,
            }
        )

    await db.customers.update_one(
        {"order_id": order_id},
        {"$set": {"refund_request.evidence_uploaded": True}},
    )

    await db.refunds.update_one(
        {"order_id": order_id},
        {"$addToSet": {"evidence_files": {"$each": saved_files}}},
        upsert=True,
    )

    if session_id:
        from app.agents.conversational_agent import process_evidence_uploaded

        await process_evidence_uploaded(order_id, session_id)

    return {
        "message": f"Uploaded {len(saved_files)} file(s)",
        "order_id": order_id,
        "files": saved_files,
    }
