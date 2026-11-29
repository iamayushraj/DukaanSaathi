import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import text

from app.database import engine, Base
from app.seed import seed_database
from app.services.whisper_stt import whisper_service
from app.routers import products, sales, voice, dashboard, reports, customers, settings, inventory


def _ensure_sqlite_columns():
    """Add new columns safely if an existing SQLite database predates schema updates."""
    if engine.dialect.name != "sqlite":
        return
    with engine.begin() as conn:
        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(user_settings)")).fetchall()]
        if cols and "voice_response_language" not in cols:
            conn.execute(
                text("ALTER TABLE user_settings ADD COLUMN voice_response_language VARCHAR NOT NULL DEFAULT 'auto'")
            )


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure data directory exists
    os.makedirs("data", exist_ok=True)
    # Create tables
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()
    # Seed database
    seed_database()
    # Load self-hosted faster-whisper model once at startup
    whisper_service.init_model()
    yield


app = FastAPI(
    title="DukaanSaathi API",
    description="Voice-first AI shop assistant for Indian shopkeepers",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS – restrict to configured origins (never combine wildcard '*' with credentials)
_raw_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173",
)
_allowed_origins = [o.strip().rstrip("/") for o in _raw_origins.split(",") if o.strip()]
_allowed_origin_regex = os.getenv("CORS_ORIGIN_REGEX", "").strip() or None

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_origin_regex=_allowed_origin_regex,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Routers
app.include_router(products.router)
app.include_router(sales.router)
app.include_router(voice.router)
app.include_router(inventory.router)
app.include_router(dashboard.router)
app.include_router(reports.router)
app.include_router(customers.router)
app.include_router(settings.router)


@app.get("/api/health")
def health_check():
    return {"status": "healthy"}
