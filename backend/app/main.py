"""
DCE-Assistant — FastAPI application entry point.
数据中心能效优化研究助手

Run with:
    python main.py
or:
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
"""

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# ── Ensure the app package root is on sys.path ───────────────────────────────
# This lets all modules use absolute imports (e.g. `from core.database import …`)
# regardless of where the process is started from.
APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

# ── Load environment variables before any other local imports ─────────────────
from dotenv import load_dotenv

_backend_root = APP_DIR.parent
load_dotenv(_backend_root / ".env", override=False)

# ── Local imports (after path / env setup) ────────────────────────────────────
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import (
    APP_DESCRIPTION,
    APP_NAME,
    APP_VERSION,
    CORS_ORIGINS,
    DEBUG,
    HOST,
    PORT,
)
from core.database import Base, engine

# Import all models so SQLAlchemy registers them before create_all()
import models.user       # noqa: F401
import models.chat       # noqa: F401
import models.knowledge  # noqa: F401
import models.research   # noqa: F401
import models.energy     # noqa: F401  — PUERecord, CarbonReport

from routers import auth_router, chat_router, session_router
from routers.knowledge_router import router as knowledge_router
from routers.memory_router import router as memory_router
from routers.energy_router import router as energy_router
from routers.research_router import router as research_router

try:
    from core.milvus_client import connect_milvus, disconnect_milvus
    from services.milvus_service import milvus_service
    _milvus_available = True
except Exception:  # pragma: no cover
    _milvus_available = False
    connect_milvus = disconnect_milvus = lambda *a, **kw: None  # type: ignore
    milvus_service = None  # type: ignore

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────────────────────
    logger.info("=" * 60)
    logger.info("  %s  v%s", APP_NAME, APP_VERSION)
    logger.info("  数据中心能效优化研究助手")
    logger.info("=" * 60)

    # Create database tables (idempotent — skips existing tables)
    logger.info("Initialising database tables…")
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables ready ✓")
    except Exception as exc:
        logger.error("Failed to initialise database: %s", exc)
        # Don't crash the server — the DB might not be available yet in dev

    # Optional: verify Redis connectivity
    try:
        from core.redis_client import cache
        if cache.ping():
            logger.info("Redis connection verified ✓")
        else:
            logger.warning("Redis is not reachable — session caching disabled")
    except Exception as exc:
        logger.warning("Redis check failed: %s", exc)

    # Connect to Milvus and ensure collections exist
    if _milvus_available:
        try:
            connect_milvus()
            milvus_service.ensure_collections()
            logger.info("Milvus collections ready ✓")
        except Exception as exc:
            logger.warning("Milvus initialisation failed: %s", exc)
    else:
        logger.warning("Milvus client not available — vector search disabled")

    logger.info("Server started — listening on %s:%s", HOST, PORT)
    logger.info("API docs: http://%s:%s/docs", HOST if HOST != "0.0.0.0" else "127.0.0.1", PORT)

    yield  # ── Application is running ────────────────────────────────────────

    # ── Shutdown ──────────────────────────────────────────────────────────────
    logger.info("DCE-Assistant shutting down…")
    if _milvus_available:
        disconnect_milvus()


# ── Application factory ───────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=APP_NAME,
        description=APP_DESCRIPTION,
        version=APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ──────────────────────────────────────────────────────────────────
    allow_all = CORS_ORIGINS == ["*"] or "*" in CORS_ORIGINS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if allow_all else CORS_ORIGINS,
        allow_credentials=not allow_all,   # credentials + wildcard is invalid
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Session-Id", "X-Request-Id", "X-Research-ID"],
    )

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(auth_router.router)
    app.include_router(session_router.router)
    app.include_router(chat_router.router)
    app.include_router(knowledge_router)
    app.include_router(memory_router)
    app.include_router(energy_router)
    app.include_router(research_router)

    # ── Root endpoints ────────────────────────────────────────────────────────

    @app.get("/", tags=["Root"], summary="API root — health check")
    async def root() -> dict:
        return {
            "name": APP_NAME,
            "version": APP_VERSION,
            "description": APP_DESCRIPTION,
            "status": "running",
            "docs": "/docs",
        }

    @app.get("/health", tags=["Root"], summary="Liveness probe")
    async def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()

# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        reload=DEBUG,
        log_level="debug" if DEBUG else "info",
        access_log=True,
    )
