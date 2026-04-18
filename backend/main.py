"""
NEXUS AI SUITE — main.py
FastAPI Backend Entry Point — Modular Monolith Architecture
"""

import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from loguru import logger
from pydantic_settings import BaseSettings

from backend.core.database import create_all_tables


# ─── Settings ─────────────────────────────────────────────────────────────────

class AppSettings(BaseSettings):
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 8000
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    TEMP_DIR: str = "./temp_workspace"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = AppSettings()


# ─── Logging ──────────────────────────────────────────────────────────────────

logger.add(
    "logs/nexus_{time:YYYY-MM-DD}.log",
    rotation="00:00",    # Rotasi tengah malam
    retention="14 days",
    level=settings.LOG_LEVEL,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
)


# ─── Startup & Shutdown ───────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inisialisasi saat startup, cleanup saat shutdown."""
    # Startup
    logger.info("=" * 60)
    logger.info("NEXUS AI SUITE — Starting up...")
    logger.info("=" * 60)

    # Buat direktori yang diperlukan
    os.makedirs(settings.TEMP_DIR, exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    os.makedirs("./data_storage", exist_ok=True)
    os.makedirs("./temp_workspace/academic", exist_ok=True)
    os.makedirs("./temp_workspace/media", exist_ok=True)

    # Inisialisasi database
    create_all_tables()

    # Start background scheduler
    try:
        from backend.scheduler import start_scheduler
        start_scheduler()
        logger.info("Background scheduler: aktif ✓")
    except Exception as e:
        logger.warning(f"Background scheduler gagal start: {e}")

    logger.info("NEXUS AI SUITE: Semua sistem siap ✓")
    logger.info(f"API tersedia di: http://{settings.APP_HOST}:{settings.APP_PORT}")
    logger.info(f"Docs: http://{settings.APP_HOST}:{settings.APP_PORT}/docs")

    yield

    # Shutdown
    logger.info("NEXUS AI SUITE — Shutting down...")
    try:
        from backend.scheduler import stop_scheduler
        stop_scheduler()
    except Exception:
        pass
    logger.info("NEXUS AI SUITE — Shutdown selesai")


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="NEXUS AI SUITE",
    description="AI Multi-Agent Personal Productivity Platform — Zero Cost Architecture",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],  # Streamlit only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ─── Routers ──────────────────────────────────────────────────────────────────

from backend.api.routers import academic, finance, market, media

app.include_router(academic.router, prefix="/api/academic", tags=["Academic Agent"])
app.include_router(finance.router,  prefix="/api/finance",  tags=["Finance Agent"])
app.include_router(market.router,   prefix="/api/market",   tags=["Market Intelligence"])
app.include_router(media.router,    prefix="/api/media",    tags=["Media Agent"])


# ─── Health Check ─────────────────────────────────────────────────────────────

@app.get("/", tags=["System"])
async def root():
    return {
        "status": "online",
        "app": "NEXUS AI SUITE",
        "version": "1.0.0",
        "architecture": "Modular Monolith",
        "agents": ["Academic", "Finance", "Market", "Image", "Video Generation", "Video Editor"],
    }


@app.get("/health", tags=["System"])
async def health_check():
    from backend.core.database import engine
    try:
        with engine.connect() as conn:
            conn.execute(__import__("sqlalchemy").text("SELECT 1"))
        db_status = "online"
    except Exception:
        db_status = "error"

    return {
        "status": "healthy",
        "database": db_status,
        "timestamp": __import__("datetime").datetime.now().isoformat(),
    }


# ─── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
