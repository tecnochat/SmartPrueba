"""FastAPI application entrypoint for AI Sheet Platform."""

from __future__ import annotations

import logging
import os
import sqlite3
import sys
from contextlib import asynccontextmanager
from logging.handlers import RotatingFileHandler

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes.chat import router as chat_router
from api.routes.config import router as config_router
from api.routes.sheets import router as sheets_router
from api.middleware import setup_error_handling

# Load environment variables
load_dotenv()

# ── Logging configuration ──────────────────────────────────────────────
LOG_DIR = os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        RotatingFileHandler(
            os.path.join(LOG_DIR, "api.log"),
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        ),
    ],
)

logger = logging.getLogger(__name__)


def _build_runtime():
    """Build AgentRuntime (called once at startup via lifespan)."""
    from agent.core.agent import AgentRuntime
    from agent.validation.validator import ResponseValidator
    from providers import get_provider
    from services.hybrid_storage import HybridStorageService
    from services.memory_service import MemoryService
    from tools import tool_registry as _tool_registry
    from schema_manager.manager import SchemaManager

    provider_name = os.getenv("ACTIVE_PROVIDER", "gemini")
    key_map = {
        "gemini": "GEMINI_API_KEY",
        "openai": "OPENAI_API_KEY",
        "claude": "ANTHROPIC_API_KEY",
        "deepseek": "DEEPSEEK_API_KEY",
    }
    env_var = key_map.get(provider_name)
    api_key = os.getenv(env_var, "").strip() or None if env_var else None

    if not api_key:
        logger.warning("No API key found for provider '%s' (env: %s). Running in demo mode.", provider_name, env_var)
        return None

    try:
        provider = get_provider(provider_name, api_key)
    except ValueError as e:
        logger.warning("Could not initialize provider '%s': %s", provider_name, e)
        return None

    memory_service = MemoryService()
    validator = ResponseValidator()
    storage = HybridStorageService()
    _tool_registry.set_sheets_service(storage)
    schema_mgr = SchemaManager(storage)
    return AgentRuntime(
        provider=provider,
        tool_registry=_tool_registry,
        memory_manager=memory_service,
        validator=validator,
        schema_manager=schema_mgr,
    )


def _check_health_ready() -> tuple[bool, dict]:
    """Check readiness: SQLite accessible, provider configured."""
    issues = []
    # Check SQLite
    data_dir = os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))
    db_path = os.path.join(data_dir, "conversations.db")
    try:
        conn = sqlite3.connect(db_path, timeout=5)
        conn.execute("SELECT 1")
        conn.close()
    except Exception as e:
        issues.append(f"SQLite: {e}")

    # Check provider key
    provider_name = os.getenv("ACTIVE_PROVIDER", "gemini")
    key_map = {
        "gemini": "GEMINI_API_KEY",
        "openai": "OPENAI_API_KEY",
        "claude": "ANTHROPIC_API_KEY",
        "deepseek": "DEEPSEEK_API_KEY",
    }
    env_var = key_map.get(provider_name)
    api_key = os.getenv(env_var, "").strip() if env_var else ""
    if not api_key:
        issues.append(f"No API key for {provider_name}")

    return (len(issues) == 0, {"issues": issues})


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build runtime once at startup, store in app.state."""
    app.state.runtime = _build_runtime()
    from services.memory_service import MemoryService
    from agent.validation.validator import ResponseValidator
    app.state.memory_service = MemoryService()
    app.state.validator = ResponseValidator()
    logger.info("Application started. Runtime: %s", "OK" if app.state.runtime else "demo mode")
    yield
    logger.info("Application shutting down.")


app = FastAPI(
    title="AI Sheet Platform API",
    description="Backend API for the AI-powered Google Sheets platform.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────
origins_str = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3001,http://localhost:3002")
origins = [o.strip() for o in origins_str.split(",") if o.strip()]

# Validate origins: reject wildcards in production
for origin in origins:
    if origin == "*":
        logger.warning("CORS origin '*' detected — this is insecure. Consider restricting to specific origins.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key", "X-Owner-Id", "Authorization"],
)

# ── Error handling + logging middleware ─────────────────────────────────
setup_error_handling(app)

# ── Routers ───────────────────────────────────────────────────────────────
app.include_router(chat_router)
app.include_router(config_router)
app.include_router(sheets_router)


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/live", tags=["health"])
async def health_live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
async def health_ready():
    ok, details = _check_health_ready()
    status_code = 200 if ok else 503
    return JSONResponse(
        content={"status": "ok" if ok else "degraded", **details},
        status_code=status_code,
    )
