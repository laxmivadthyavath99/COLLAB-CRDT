import logging
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.routers import websocket, rooms, analysis

# Force development CORS
os.environ["ALLOWED_ORIGINS"] = "*"

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION)

    # CORS Middleware - MUST be added before routers
    origins = settings.origins_list
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    logger.info(f"✅ CORS configured with origins: {origins}")

    # Include routers
    app.include_router(websocket.router, tags=["WebSocket"])
    app.include_router(rooms.router, tags=["Rooms"])
    app.include_router(analysis.router, tags=["Analysis"])

    # Health check endpoint
    @app.get("/api/health")
    async def health():
        return {"status": "ok", "service": "CollabCRDT Backend"}

    # Startup event
    @app.on_event("startup")
    async def startup():
        logger.info(f"🚀 {settings.APP_NAME} v{settings.APP_VERSION} starting up")
        logger.info(f"   DEBUG: {settings.DEBUG}")
        logger.info(f"   ALLOWED_ORIGINS: {os.getenv('ALLOWED_ORIGINS', '*')}")
        logger.info(f"   CORS origins: {origins}")
        logger.info(f"   Max rooms: {settings.MAX_ROOMS}")
        logger.info(f"   Max clients per room: {settings.MAX_CLIENTS_PER_ROOM}")

    # Shutdown event
    @app.on_event("shutdown")
    async def shutdown():
        logger.info("🛑 Shutting down CollabCRDT backend")

    return app


# Create the app instance
app = create_app()