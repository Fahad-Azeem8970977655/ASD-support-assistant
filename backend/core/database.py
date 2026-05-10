"""
core/database.py
================
Database configuration using SQLAlchemy async engine.
We use async SQLAlchemy for non-blocking database operations,
which is crucial for a responsive FastAPI application.

Tables created:
- users: Child/therapist/parent profiles
- sessions: Chat session tracking
- messages: Individual chat messages
- emotions: Emotion detection logs
- activities: Routine/activity logs
- documents: Uploaded PDF metadata

FIXES APPLIED:
  [DB1] Removed pool_size / max_overflow — SQLite + aiosqlite uses NullPool,
        those args are only valid for PostgreSQL / MySQL engines.
  [DB2] Added NullPool import and explicit poolclass=NullPool for aiosqlite.
        NullPool is the correct pool for SQLite because SQLite does not support
        concurrent connections from multiple threads/coroutines.
  [DB3] Added connect_args={"check_same_thread": False} for aiosqlite safety.
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy import String, Text, DateTime, Float, Integer, Boolean, ForeignKey
from sqlalchemy.pool import NullPool                    # FIX [DB2]
from datetime import datetime
from typing import Optional, AsyncGenerator
from core.config import settings
import logging

logger = logging.getLogger(__name__)


# ── Base class for all ORM models ──────────────────────────────────────────────
class Base(DeclarativeBase):
    """All database models inherit from this base class."""
    pass


# ── Async Engine ───────────────────────────────────────────────────────────────
# FIX [DB1] + [DB2]:
#   - Removed pool_size, max_overflow (not supported by SQLite/NullPool)
#   - Added poolclass=NullPool  (correct for aiosqlite)
#   - Added connect_args check_same_thread=False (safe for async use)
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
    poolclass=NullPool,                                 # FIX [DB2]
    connect_args={"check_same_thread": False},          # FIX [DB3]
)

# ── Session Factory ────────────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,    # Keep objects usable after commit
    autocommit=False,
    autoflush=False,
)


# ── ORM Models ─────────────────────────────────────────────────────────────────

class UserProfile(Base):
    """
    Stores profiles for children, parents, therapists, and teachers.
    The 'role' field determines what UI mode and prompts to use.
    """
    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="parent")  # parent|child|therapist|teacher
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    asd_level: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # level1|level2|level3
    interests: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # comma-separated
    triggers: Mapped[Optional[str]] = mapped_column(Text, nullable=True)   # known sensory triggers
    communication_style: Mapped[str] = mapped_column(String(50), default="verbal")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    sessions: Mapped[list["ChatSession"]] = relationship("ChatSession", back_populates="user")
    emotions: Mapped[list["EmotionLog"]] = relationship("EmotionLog", back_populates="user")
    activities: Mapped[list["ActivityLog"]] = relationship("ActivityLog", back_populates="user")


class ChatSession(Base):
    """
    Tracks individual chat sessions.
    Each session has its own memory/context window.
    """
    __tablename__ = "chat_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user_profiles.id"))
    mode: Mapped[str] = mapped_column(String(50), default="general")  # general|therapy|social|routine
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    user: Mapped["UserProfile"] = relationship("UserProfile", back_populates="sessions")
    messages: Mapped[list["ChatMessage"]] = relationship("ChatMessage", back_populates="session")


class ChatMessage(Base):
    """
    Individual messages in a chat session.
    Stores both user messages and AI responses.
    """
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[str] = mapped_column(String(100), ForeignKey("chat_sessions.session_id"))
    role: Mapped[str] = mapped_column(String(20))  # user|assistant|system
    content: Mapped[str] = mapped_column(Text, nullable=False)
    emotion_detected: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    emotion_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    sources_used: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # RAG sources JSON

    session: Mapped["ChatSession"] = relationship("ChatSession", back_populates="messages")


class EmotionLog(Base):
    """
    Tracks emotion detections over time for mood history dashboard.
    """
    __tablename__ = "emotion_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user_profiles.id"))
    emotion: Mapped[str] = mapped_column(String(50))
    confidence: Mapped[float] = mapped_column(Float)
    text_snippet: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    context: Mapped[str] = mapped_column(String(50), default="chat")  # chat|voice|manual
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["UserProfile"] = relationship("UserProfile", back_populates="emotions")


class ActivityLog(Base):
    """
    Logs completed activities and routines for progress tracking.
    """
    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("user_profiles.id"))
    activity_type: Mapped[str] = mapped_column(String(100))  # routine|social_skill|therapy|exercise
    activity_name: Mapped[str] = mapped_column(String(200))
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["UserProfile"] = relationship("UserProfile", back_populates="activities")


class UploadedDocument(Base):
    """
    Tracks uploaded PDF documents and their indexing status.
    """
    __tablename__ = "uploaded_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255))
    original_name: Mapped[str] = mapped_column(String(255))
    file_size: Mapped[int] = mapped_column(Integer)
    doc_type: Mapped[str] = mapped_column(String(50), default="general")  # research|therapy|guide
    chunks_count: Mapped[int] = mapped_column(Integer, default=0)
    indexed: Mapped[bool] = mapped_column(Boolean, default=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# ── Database Utilities ─────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database sessions.
    Usage: db: AsyncSession = Depends(get_db)

    The 'async with' ensures the session is always closed,
    even if an exception occurs.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()    # Auto-commit on success
        except Exception:
            await session.rollback()  # Rollback on error
            raise


async def create_tables():
    """
    Create all database tables.
    Called once on application startup.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ Database tables created successfully")
