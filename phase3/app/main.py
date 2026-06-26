import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import websocket, rooms, analysis

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="Collaborative Code Editor backend using CRDTs (Yjs + FastAPI)",
    )

    # CORS - allow frontend origins
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routers
    app.include_router(websocket.router)
    app.include_router(rooms.router)
    app.include_router(analysis.router)

    @app.on_event("startup")
    async def startup():
        logger.info(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} starting up")
        logger.info(f"   CORS origins: {settings.origins_list}")
        logger.info(f"   Max rooms: {settings.MAX_ROOMS}")

    @app.on_event("shutdown")
    async def shutdown():
        logger.info("Shutting down CollabCRDT backend")

    return app


app = create_app()
