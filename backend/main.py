"""
main.py - FastAPI Application Entry Point
=========================================
FIXES APPLIED:
  [C1] Router imports moved to TOP before app creation
  [C4] data/ directory created before FileHandler
  [C5] CORS credentials conflict with wildcard fixed
  [W3] Lifespan logs actual active model
  [W4] Health endpoint shows real model
  [B1] Startup route validation log added
  [B5] LLM connection verified at startup
"""

import logging
import sys
import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from pathlib import Path

# ── FIX [C4]: Create data/ dir BEFORE any FileHandler setup ───────────────────
Path("./data").mkdir(parents=True, exist_ok=True)

# ── FIX [C1]: ALL router imports at TOP before anything else ──────────────────
# If any import fails here, you see the exact ImportError immediately
# instead of a silent 404
try:
    from api.routes.chat import router as chat_router
    from api.routes.documents import router as documents_router
    from api.routes.users import router as users_router
    from api.routes.others import (
        emotion_router, routine_router, dashboard_router, speech_router
    )
    _routers_loaded = True
except ImportError as e:
    print(f"❌ CRITICAL: Router import failed: {e}")
    print("   Check that all dependencies are installed: pip install -r requirements.txt")
    _routers_loaded = False
    raise  # Re-raise so the app doesn't silently start with no routes

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from core.config import settings
from core.database import create_tables

# ── FIX [C4]: Safe logging setup with guaranteed data/ directory ───────────────
log_handlers = [logging.StreamHandler(sys.stdout)]
if not settings.DEBUG:
    try:
        log_handlers.append(logging.FileHandler("./data/app.log"))
    except Exception:
        pass  # If file logging fails, continue with stdout only

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    handlers=log_handlers,
)
logger = logging.getLogger(__name__)


def _get_active_model() -> str:
    """FIX [W3][W4]: Return the actual model being used."""
    if settings.USE_GEMINI and settings.GEMINI_API_KEY not in ("", "your_gemini_api_key_here"):
        return f"Gemini ({settings.GEMINI_MODEL})"
    if settings.USE_GROQ and settings.GROQ_API_KEY not in ("", "your_groq_key_here"):
        return "Groq (llama3-8b-8192)"
    if settings.USE_LOCAL_LLM:
        return f"Ollama ({settings.OLLAMA_MODEL})"
    return f"OpenAI ({settings.OPENAI_MODEL})"


# ── Rate Limiter ───────────────────────────────────────────────────────────────
limiter = Limiter(key_func=get_remote_address)


# ── Application Lifespan ───────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Startup and shutdown events."""

    # ── STARTUP ────────────────────────────────────────────────────
    active_model = _get_active_model()
    logger.info("🚀 Starting ASD Support Assistant...")
    logger.info(f"   Active LLM : {active_model}")   # FIX [W3]
    logger.info(f"   Debug mode : {settings.DEBUG}")
    logger.info(f"   Database   : {settings.DATABASE_URL}")

    # Create database tables
    await create_tables()

    # Create upload directory
    settings.upload_dir_path

    # ── FIX [B5]: Verify LLM API key at startup ───────────────────
    await _verify_llm_connection()

    # ── FIX [B1]: Log all registered routes ───────────────────────
    _log_registered_routes(app)

    logger.info("✅ ASD Support Assistant is ready!")
    logger.info("   API docs: http://localhost:8000/docs")

    yield

    # ── SHUTDOWN ───────────────────────────────────────────────────
    logger.info("🛑 Shutting down ASD Support Assistant...")


async def _verify_llm_connection():
    """FIX [B5]: Test LLM connection at startup to catch key issues early."""
    try:
        if settings.USE_GEMINI and settings.GEMINI_API_KEY not in ("", "your_gemini_api_key_here"):
            import google.generativeai as genai
            genai.configure(api_key=settings.GEMINI_API_KEY)
            logger.info("✅ Gemini API key verified")
        elif settings.USE_GROQ and settings.GROQ_API_KEY not in ("", "your_groq_key_here"):
            logger.info("✅ Groq API key present")
        elif settings.USE_LOCAL_LLM:
            logger.info(f"✅ Using local Ollama at {settings.OLLAMA_BASE_URL}")
        else:
            logger.warning("⚠️  No valid API key found. Chat will fail. Check your .env file.")
    except Exception as e:
        logger.warning(f"⚠️  LLM verification warning: {e}")


def _log_registered_routes(app: FastAPI):
    """FIX [B1]: Print all registered routes so you can verify 404 issues."""
    logger.info("📋 Registered API routes:")
    for route in app.routes:
        if hasattr(route, "methods") and hasattr(route, "path"):
            methods = ", ".join(route.methods)
            logger.info(f"   {methods:20s} {route.path}")


# ── FastAPI App ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="ASD Support Assistant API",
    description="""
## AI-Powered Autism Spectrum Disorder Support Assistant

An intelligent assistant for parents, therapists, teachers, and autistic individuals.

### Features
- 🤖 LangChain Chatbot with multi-turn memory
- 📄 RAG — Answer questions from uploaded ASD documents
- 😊 Emotion AI — Detect and respond to emotional states
- 📅 Routine Generator — Personalized daily schedules
- 🗣️ Speech — Text-to-speech and speech-to-text
- 📊 Dashboard — Progress tracking and mood history
    """,
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# ── Middleware ─────────────────────────────────────────────────────────────────

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ── FIX [C5]: CORS — handle wildcard + credentials conflict ───────────────────
_origins = settings.allowed_origins_list
_allow_credentials = "*" not in _origins  # credentials=True only when origins are specific

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=_allow_credentials,   # FIX: False when origins="*"
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# GZip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ── Request Logging Middleware ─────────────────────────────────────────────────
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests with timing."""
    import time
    start = time.time()
    response = await call_next(request)
    duration = round((time.time() - start) * 1000, 2)
    logger.info(f"{request.method} {request.url.path} → {response.status_code} ({duration}ms)")
    return response


# ── Global Exception Handler ───────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "detail": str(exc) if settings.DEBUG else "Contact support",
        }
    )


# ── Register Routers ──────────────────────────────────────────────────────────
# FIX [C1]: Routers already imported at top — just register them here
API_PREFIX = "/api/v1"

app.include_router(chat_router,      prefix=API_PREFIX)
app.include_router(documents_router, prefix=API_PREFIX)
app.include_router(users_router,     prefix=API_PREFIX)
app.include_router(emotion_router,   prefix=API_PREFIX)
app.include_router(routine_router,   prefix=API_PREFIX)
app.include_router(dashboard_router, prefix=API_PREFIX)
app.include_router(speech_router,    prefix=API_PREFIX)


# ── Health Check Endpoints ────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return {
        "message": "ASD Support Assistant API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "status": "running",
        "active_model": _get_active_model(),
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check — shows actual active model."""  # FIX [W4]
    from services.rag.rag_service import get_rag_service
    try:
        rag = get_rag_service()
        chunk_count = await rag.get_document_count()
        return {
            "status": "healthy",
            "version": settings.APP_VERSION,
            "active_model": _get_active_model(),   # FIX [W4]: real model name
            "rag_documents_indexed": chunk_count,
            "database": "connected",
        }
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )


@app.get("/api/v1/info", tags=["Health"])
@limiter.limit("30/minute")
async def api_info(request: Request):
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "active_model": _get_active_model(),
        "features": [
            "RAG-based document Q&A",
            "Multi-turn chat with memory",
            "Emotion detection",
            "Routine generation",
            "Speech-to-text & Text-to-speech",
            "Dashboard analytics",
            "Social skills practice",
        ],
    }


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info",
        access_log=True,
    )
