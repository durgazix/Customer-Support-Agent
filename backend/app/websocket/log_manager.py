import asyncio
import json
import logging
from typing import Set

from fastapi import WebSocket

logger = logging.getLogger(__name__)

_connections: Set[WebSocket] = set()
_lock = asyncio.Lock()


async def connect(websocket: WebSocket) -> None:
    await websocket.accept()
    async with _lock:
        _connections.add(websocket)
    logger.info("WebSocket client connected. Total: %d", len(_connections))


async def disconnect(websocket: WebSocket) -> None:
    async with _lock:
        _connections.discard(websocket)
    logger.info("WebSocket client disconnected. Total: %d", len(_connections))


async def broadcast_log(log_entry: dict) -> None:
    if not _connections:
        return

    payload = json.dumps(
        {
            "type": "agent_log",
            "data": {
                "order_id": log_entry.get("order_id"),
                "session_id": log_entry.get("session_id"),
                "step": log_entry.get("step"),
                "timestamp": log_entry.get("timestamp").isoformat()
                if log_entry.get("timestamp")
                else None,
            },
        },
        default=str,
    )

    dead: list[WebSocket] = []
    async with _lock:
        connections = list(_connections)

    for ws in connections:
        try:
            await ws.send_text(payload)
        except Exception:
            dead.append(ws)

    if dead:
        async with _lock:
            for ws in dead:
                _connections.discard(ws)
