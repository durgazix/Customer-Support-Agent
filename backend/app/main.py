import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database.mongodb import close_db, connect_db
from app.database.seed import seed_database
from app.routes import auth_routes, chat, customer, dashboard, refund, upload, voice
from app.routes.auth import init_users
from app.websocket.log_manager import connect, disconnect

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    init_users()
    await connect_db()
    await seed_database()
    logger.info("Application started")
    yield
    await close_db()
    logger.info("Application shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.api_prefix
    app.include_router(auth_routes.router, prefix=prefix)
    app.include_router(chat.router, prefix=prefix)
    app.include_router(voice.router, prefix=prefix)
    app.include_router(refund.router, prefix=prefix)
    app.include_router(upload.router, prefix=prefix)
    app.include_router(customer.router, prefix=prefix)
    app.include_router(dashboard.router, prefix=prefix)

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": settings.app_name}

    @app.websocket("/ws/logs")
    async def websocket_logs(websocket: WebSocket):
        await connect(websocket)
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            await disconnect(websocket)

    return app


app = create_app()
