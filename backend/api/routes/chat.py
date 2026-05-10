"""
api/routes/chat.py
==================
FastAPI router for all chat endpoints.

FIXES APPLIED:
  [C1] Auto-create user profile if user_id not found instead of hard 404.
       The frontend sends a generated user_id (timestamp-based) on first load
       but never calls POST /api/v1/users/ first, so the user row does not
       exist yet — causing the 404. We now auto-create a default profile.
  [C2] Background task uses its own independent DB session (no engine leak).
       Previously _get_background_db_session() created a new engine every call.
       Now it reuses AsyncSessionLocal from core.database directly.
  [C3] ChatbotService is a singleton (not recreated per request)
  [W1] await db.refresh(ai_msg) added after flush()
  [W2] import json moved to top of file
  [W5] ConversationBufferWindowMemory deprecation handled
  [W6] mode.value safely extracted with str() conversion
  [B2] Request ID added to log entries
"""

import uuid
import json
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.config import settings
from core.database import get_db, AsyncSessionLocal, ChatSession, ChatMessage, EmotionLog, UserProfile
from models.schemas import (
    ChatRequest, ChatResponse, ChatHistoryResponse,
    SuccessResponse, ErrorResponse
)
from services.memory.chatbot_service import ChatbotService
from services.rag.rag_service import RAGService, get_rag_service
from services.emotion.emotion_service import EmotionService, get_emotion_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])


# ── FIX [C3]: Singleton ChatbotService ────────────────────────────────────────
_chatbot_instance: Optional[ChatbotService] = None


def get_chatbot_service(
    rag_service: RAGService = Depends(get_rag_service),
    emotion_service: EmotionService = Depends(get_emotion_service),
) -> ChatbotService:
    """
    FIX [C3]: Return singleton ChatbotService.
    Only creates a new instance on the very first request.
    """
    global _chatbot_instance
    if _chatbot_instance is None:
        logger.info("🤖 Creating ChatbotService singleton...")
        _chatbot_instance = ChatbotService(rag_service, emotion_service)
    return _chatbot_instance


# ── FIX [W6]: Safe mode extraction ───────────────────────────────────────────
def _safe_mode_value(mode) -> str:
    """Extract string value from enum or string safely."""
    if hasattr(mode, "value"):
        return mode.value
    return str(mode)


# ══════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════

@router.post("/message", response_model=ChatResponse, summary="Send a chat message")
async def send_message(
    request: ChatRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    chatbot: ChatbotService = Depends(get_chatbot_service),
):
    """
    Send a message to ARIA and receive an AI response.

    - Auto-creates a default user profile if the user_id doesn't exist yet
    - Detects emotional state from your message
    - Searches knowledge base documents (RAG)
    - Generates personalized, empathetic response
    - Returns follow-up suggestions
    """
    # FIX [B2]: Unique request ID for tracing in logs
    req_id = uuid.uuid4().hex[:8]
    logger.info(f"[{req_id}] Chat request — user={request.user_id} session={request.session_id}")

    try:
        # ── FIX [C1]: Get or auto-create user ────────────────────
        # The frontend generates a user_id locally (timestamp-based) and sends
        # it without first calling POST /api/v1/users/.
        # Instead of returning 404, we create a default profile automatically
        # so the chat works immediately on first use.
        user_result = await db.execute(
            select(UserProfile).where(UserProfile.id == request.user_id)
        )
        user = user_result.scalar_one_or_none()

        if not user:
            logger.info(f"[{req_id}] User {request.user_id} not found — auto-creating default profile")
            user = UserProfile(
                id=request.user_id,
                name="Guest User",
                role=getattr(request, "role", "parent"),   # use role from request if provided
                age=None,
                asd_level=None,
                interests=None,
                triggers=None,
                communication_style="verbal",
            )
            db.add(user)
            await db.flush()   # write to DB so FK constraints succeed below
            logger.info(f"[{req_id}] ✅ Auto-created user profile id={request.user_id}")

        # ── FIX [W6]: Safe mode extraction ───────────────────────
        mode_str = _safe_mode_value(request.mode)

        # ── Get or create DB session record ───────────────────────
        session_result = await db.execute(
            select(ChatSession).where(ChatSession.session_id == request.session_id)
        )
        session = session_result.scalar_one_or_none()
        if not session:
            session = ChatSession(
                session_id=request.session_id,
                user_id=request.user_id,
                mode=mode_str,
            )
            db.add(session)

        # ── User profile for personalization ──────────────────────
        user_profile = {
            "name":                user.name,
            "age":                 user.age,
            "role":                user.role,
            "asd_level":           user.asd_level,
            "interests":           user.interests,
            "triggers":            user.triggers,
            "communication_style": user.communication_style,
        }

        # ── Call chatbot (FIX [C3]: reuses singleton) ─────────────
        result = await chatbot.chat(
            session_id=request.session_id,
            user_message=request.message,
            mode=mode_str,
            role=user.role,
            use_rag=request.use_rag,
            user_profile=user_profile,
        )
        logger.info(f"[{req_id}] LLM response generated — emotion={result['emotion_detected']['label']}")

        # ── Save user message ─────────────────────────────────────
        user_msg = ChatMessage(
            session_id=request.session_id,
            role="user",
            content=request.message,
            emotion_detected=result["emotion_detected"]["label"],
            emotion_score=result["emotion_detected"]["score"],
            timestamp=datetime.utcnow(),
        )
        db.add(user_msg)

        # ── Save AI response ──────────────────────────────────────
        ai_msg = ChatMessage(
            session_id=request.session_id,
            role="assistant",
            content=result["response"],
            sources_used=json.dumps(result.get("sources", [])),
            timestamp=datetime.utcnow(),
        )
        db.add(ai_msg)

        # ── FIX [W1]: refresh to get DB-generated ID ──────────────
        await db.flush()
        await db.refresh(ai_msg)
        message_id = ai_msg.id or 0

        # ── FIX [C2]: Background task reuses AsyncSessionLocal ────
        # Previously created a brand-new engine per call (memory/conn leak).
        # Now reuses the shared AsyncSessionLocal from core.database.
        emotion_label     = result["emotion_detected"]["label"]
        emotion_score_val = result["emotion_detected"]["score"]
        user_id_val       = request.user_id
        message_snippet   = request.message[:200]

        async def save_emotion_log():
            """
            FIX [C2]: Independent session using the shared AsyncSessionLocal.
            No reference to the request-scoped 'db' — that session is already
            closed by the time this background task runs.
            """
            async with AsyncSessionLocal() as bg_db:
                try:
                    emotion_log = EmotionLog(
                        user_id=user_id_val,
                        emotion=emotion_label,
                        confidence=emotion_score_val,
                        text_snippet=message_snippet,
                        context="chat",
                    )
                    bg_db.add(emotion_log)
                    await bg_db.commit()
                    logger.debug(f"[{req_id}] Emotion log saved: {emotion_label}")
                except Exception as bg_err:
                    await bg_db.rollback()
                    logger.error(f"[{req_id}] Background emotion log failed: {bg_err}")

        background_tasks.add_task(save_emotion_log)

        # ── Return response ───────────────────────────────────────
        return ChatResponse(
            session_id=request.session_id,
            message_id=message_id,
            response=result["response"],
            emotion_detected=result["emotion_detected"],
            sources=result.get("sources", []),
            suggestions=result.get("suggestions", []),
            mode=mode_str,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{req_id}] ❌ Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")


@router.post("/session", response_model=SuccessResponse, summary="Create new chat session")
async def create_session(
    user_id: int,
    mode: str = "general",
    db: AsyncSession = Depends(get_db),
):
    """Create a new chat session and return the session_id."""
    try:
        user_result = await db.execute(
            select(UserProfile).where(UserProfile.id == user_id)
        )
        if not user_result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="User not found")

        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        session = ChatSession(session_id=session_id, user_id=user_id, mode=mode)
        db.add(session)

        return SuccessResponse(
            message="Session created",
            data={"session_id": session_id, "user_id": user_id, "mode": mode}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
async def get_chat_history(
    session_id: str,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """Get chat history for a session."""
    try:
        result = await db.execute(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.timestamp.asc())
            .limit(limit)
        )
        messages = result.scalars().all()

        return ChatHistoryResponse(
            session_id=session_id,
            messages=[
                {
                    "id":            msg.id,
                    "role":          msg.role,
                    "content":       msg.content,
                    "emotion":       msg.emotion_detected,
                    "emotion_score": msg.emotion_score,
                    "timestamp":     msg.timestamp.isoformat(),
                }
                for msg in messages
            ],
            total_messages=len(messages),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/summarize/{session_id}", response_model=SuccessResponse)
async def summarize_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
    chatbot: ChatbotService = Depends(get_chatbot_service),
):
    """Generate and save a session summary."""
    try:
        summary = await chatbot.summarize_session(session_id)

        session_result = await db.execute(
            select(ChatSession).where(ChatSession.session_id == session_id)
        )
        session = session_result.scalar_one_or_none()
        if session:
            session.summary = summary
            session.ended_at = datetime.utcnow()

        return SuccessResponse(message="Session summarized", data={"summary": summary})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/session/{session_id}", response_model=SuccessResponse)
async def clear_session(
    session_id: str,
    chatbot: ChatbotService = Depends(get_chatbot_service),
):
    """Clear session memory (start fresh conversation)."""
    chatbot.clear_session(session_id)
    return SuccessResponse(message=f"Session {session_id} cleared")


@router.get("/suggestions/{role}", summary="Get conversation starter suggestions")
async def get_suggestions(role: str = "parent"):
    """Get role-specific conversation starter suggestions."""
    suggestions = {
        "parent": [
            "My child had a meltdown today. How can I help them calm down?",
            "Can you create a morning routine for my 7-year-old?",
            "What is sensory processing disorder?",
            "How do I explain autism to my other children?",
            "What therapies are most effective for ASD Level 2?",
        ],
        "therapist": [
            "Show me evidence-based interventions for social communication",
            "Help me write an IEP goal for pragmatic language",
            "What does the research say about DIR/Floortime?",
            "Create a behavioral intervention plan template",
            "What are the latest findings on ASD and anxiety co-occurrence?",
        ],
        "child": [
            "Hi! Can you help me practice saying hello? 👋",
            "I feel sad today 😢 can you help me feel better?",
            "Can you make me a fun schedule for today? 📅",
            "Let's practice making friends! 🤝",
            "Tell me something interesting about dinosaurs 🦕",
        ],
        "teacher": [
            "How do I support a nonverbal student in a classroom of 25?",
            "Suggest accommodations for a student with sensory sensitivities",
            "Help me create a social story about lunch time",
            "What are visual supports I can use in my classroom?",
            "How do I handle aggressive behavior in a safe way?",
        ],
    }
    return {
        "role": role,
        "suggestions": suggestions.get(role, suggestions["parent"])
    }
