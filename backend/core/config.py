"""
core/config.py
==============
Central configuration - supports Gemini (FREE), Groq (FREE), OpenAI (Paid), Ollama (Local FREE)

FIXES:
  - USE_GROQ=True  (Groq is now PRIMARY — free, fast, no daily quota)
  - USE_GEMINI=False (Gemini has daily quota issues)
  - GEMINI_MODEL updated to gemini-2.0-flash (1.5-flash no longer available)
  - GROQ_MODEL added
  - GROQ_API_KEY: paste your key from https://console.groq.com/keys
"""

from pydantic_settings import BaseSettings
from functools import lru_cache
from pathlib import Path


class Settings(BaseSettings):
    # ── Application ───────────────────────────────────────────
    APP_NAME: str = "ASD Support Assistant"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    SECRET_KEY: str = "asd-project-secret-key-32-characters-ok"
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    # ── Groq (FREE — PRIMARY) ─────────────────────────────────
    # Get your free key at: https://console.groq.com/keys
    # 14,400 free requests/day, no billing needed
    USE_GROQ: bool = True
    GROQ_API_KEY: str = ""   # ← replace this
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # ── Gemini (FREE — but has daily quota limit) ─────────────
    # Disabled by default. Enable if Groq is unavailable.
    USE_GEMINI: bool = False
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"            # fixed: 1.5-flash is gone

    # ── OpenAI (Paid — fallback only) ────────────────────────
    OPENAI_API_KEY: str = "dummy-not-needed"
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"

    # ── Ollama (Local FREE — optional) ───────────────────────
    USE_LOCAL_LLM: bool = False
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3"

    # ── HuggingFace ──────────────────────────────────────────
    HUGGINGFACE_API_KEY: str = ""
    EMOTION_MODEL: str = "j-hartmann/emotion-english-distilroberta-base"

    # ── Database ─────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/asd_assistant.db"

    # ── Vector Store ─────────────────────────────────────────
    CHROMA_PERSIST_DIR: str = "./data/chroma_db"
    CHROMA_COLLECTION_NAME: str = "asd_documents"

    # ── File Upload ──────────────────────────────────────────
    MAX_UPLOAD_SIZE_MB: int = 50
    UPLOAD_DIR: str = "./data/uploads"

    # ── Speech ───────────────────────────────────────────────
    SPEECH_LANGUAGE: str = "en-US"
    TTS_LANG: str = "en"
    WHISPER_MODEL: str = "base"

    # ── RAG ──────────────────────────────────────────────────
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    RETRIEVAL_K: int = 4
    MAX_TOKENS: int = 1500
    TEMPERATURE: float = 0.7

    # ── Session ──────────────────────────────────────────────
    SESSION_TIMEOUT_MINUTES: int = 60
    MAX_MEMORY_TURNS: int = 15

    @property
    def allowed_origins_list(self) -> list:
        if self.ALLOWED_ORIGINS == "*":
            return ["*"]
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",")]

    @property
    def upload_dir_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
