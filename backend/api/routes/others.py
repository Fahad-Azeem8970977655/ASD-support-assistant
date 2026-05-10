"""
api/routes/others.py
====================
Emotion, Routine, Dashboard, Speech routers.
FIXED: All heavy imports are lazy (inside functions) to prevent
       import failures from blocking the entire app startup.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from core.database import (
    get_db, EmotionLog, ActivityLog, UserProfile,
    ChatSession, ChatMessage, UploadedDocument
)
from models.schemas import (
    EmotionAnalysisRequest, ActivityLogCreate,
    RoutineRequest, TTSRequest, SuccessResponse
)
from services.emotion.emotion_service import EmotionService, get_emotion_service
from services.rag.rag_service import RAGService, get_rag_service
from services.tts_stt.speech_service import SpeechService, get_speech_service

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════
# EMOTION ROUTER
# ══════════════════════════════════════════════════════════
emotion_router = APIRouter(prefix="/emotion", tags=["Emotion AI"])


@emotion_router.post("/analyze")
async def analyze_emotion(
    request: EmotionAnalysisRequest,
    db: AsyncSession = Depends(get_db),
    emotion_service: EmotionService = Depends(get_emotion_service),
):
    result = await emotion_service.analyze_text(request.text)
    if request.user_id:
        log = EmotionLog(
            user_id=request.user_id,
            emotion=result["label"],
            confidence=result["score"],
            text_snippet=request.text[:200],
            context=request.context,
        )
        db.add(log)
    return result


@emotion_router.get("/history/{user_id}")
async def get_emotion_history(
    user_id: int,
    days: int = 7,
    db: AsyncSession = Depends(get_db),
    emotion_service: EmotionService = Depends(get_emotion_service),
):
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(EmotionLog)
        .where(EmotionLog.user_id == user_id)
        .where(EmotionLog.timestamp >= since)
        .order_by(EmotionLog.timestamp.asc())
    )
    logs = result.scalars().all()
    emotion_history = [
        {"emotion": l.emotion, "confidence": l.confidence, "timestamp": l.timestamp.isoformat()}
        for l in logs
    ]
    trend = emotion_service.analyze_emotion_trend(emotion_history)
    return {
        "user_id": user_id, "period_days": days,
        "emotions": emotion_history, "trend_analysis": trend, "total_records": len(logs),
    }


# ══════════════════════════════════════════════════════════
# ROUTINE ROUTER
# ══════════════════════════════════════════════════════════
routine_router = APIRouter(prefix="/routine", tags=["Routine Generator"])


@routine_router.post("/generate")
async def generate_routine(
    request: RoutineRequest,
    db: AsyncSession = Depends(get_db),
    rag_service: RAGService = Depends(get_rag_service),
    emotion_service: EmotionService = Depends(get_emotion_service),
):
    from services.memory.chatbot_service import ChatbotService
    chatbot = ChatbotService(rag_service, emotion_service)

    user_result = await db.execute(select(UserProfile).where(UserProfile.id == request.user_id))
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = {
        "name": user.name, "age": user.age, "asd_level": user.asd_level,
        "interests": user.interests, "triggers": user.triggers,
        "communication_style": user.communication_style,
    }
    routine_text = await chatbot.generate_routine(
        profile=profile, schedule_type=request.schedule_type, notes=request.notes or ""
    )
    return {
        "user_id": request.user_id, "child_name": user.name,
        "schedule_type": request.schedule_type, "routine": routine_text,
        "generated_at": datetime.utcnow().isoformat(),
    }


@routine_router.post("/log-activity", response_model=SuccessResponse)
async def log_activity(activity: ActivityLogCreate, db: AsyncSession = Depends(get_db)):
    log = ActivityLog(**activity.model_dump())
    db.add(log)
    return SuccessResponse(message="Activity logged successfully")


@routine_router.get("/activities/{user_id}")
async def get_activities(user_id: int, days: int = 30, db: AsyncSession = Depends(get_db)):
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(ActivityLog)
        .where(ActivityLog.user_id == user_id)
        .where(ActivityLog.timestamp >= since)
        .order_by(ActivityLog.timestamp.desc())
    )
    activities = result.scalars().all()
    return {
        "activities": [
            {"id": a.id, "type": a.activity_type, "name": a.activity_name,
             "duration": a.duration_minutes, "completed": a.completed,
             "notes": a.notes, "timestamp": a.timestamp.isoformat()}
            for a in activities
        ],
        "total": len(activities),
        "completed": sum(1 for a in activities if a.completed),
    }


# ══════════════════════════════════════════════════════════
# DASHBOARD ROUTER
# ══════════════════════════════════════════════════════════
dashboard_router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@dashboard_router.get("/{user_id}")
async def get_dashboard(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    emotion_service: EmotionService = Depends(get_emotion_service),
):
    user_result = await db.execute(select(UserProfile).where(UserProfile.id == user_id))
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    since_7d  = datetime.utcnow() - timedelta(days=7)
    since_30d = datetime.utcnow() - timedelta(days=30)

    sessions_r = await db.execute(
        select(func.count(ChatSession.id)).where(ChatSession.user_id == user_id)
    )
    total_sessions = sessions_r.scalar() or 0

    messages_r = await db.execute(
        select(func.count(ChatMessage.id))
        .join(ChatSession, ChatSession.session_id == ChatMessage.session_id)
        .where(ChatSession.user_id == user_id)
    )
    total_messages = messages_r.scalar() or 0

    emotions_r = await db.execute(
        select(EmotionLog)
        .where(EmotionLog.user_id == user_id)
        .where(EmotionLog.timestamp >= since_7d)
    )
    recent_emotions = emotions_r.scalars().all()

    if recent_emotions:
        ecounts: dict = {}
        for e in recent_emotions:
            ecounts[e.emotion] = ecounts.get(e.emotion, 0) + 1
        dominant = max(ecounts, key=ecounts.get)
    else:
        dominant, ecounts = "neutral", {}

    acts_r = await db.execute(
        select(ActivityLog)
        .where(ActivityLog.user_id == user_id)
        .where(ActivityLog.timestamp >= since_30d)
    )
    activities = acts_r.scalars().all()
    completed = sum(1 for a in activities if a.completed)

    docs_r = await db.execute(select(func.count(UploadedDocument.id)))
    docs_count = docs_r.scalar() or 0

    score = min(
        (min(total_sessions * 5, 30))
        + (30 if dominant in ["joy", "neutral"] else 10)
        + (min(completed * 5, 40)),
        100
    )

    recommendations = []
    if total_sessions == 0:
        recommendations.append("Start your first conversation with ARIA!")
    if dominant in ["anger", "anxiety", "sadness"] and len(recent_emotions) > 3:
        recommendations.append("Consider scheduling a routine planning session to reduce anxiety")
    if completed < 3:
        recommendations.append("Try completing 3 activities this week for better progress")
    if docs_count == 0:
        recommendations.append("Upload ASD documents to enhance knowledge base answers")
    if not recommendations:
        recommendations.append("Great engagement! Try the Social Skills trainer for more benefits")

    return {
        "user": {"id": user.id, "name": user.name, "role": user.role},
        "stats": {
            "total_sessions": total_sessions, "total_messages": total_messages,
            "activities_completed": completed, "documents_uploaded": docs_count,
            "progress_score": score,
        },
        "emotions": {
            "dominant_7days": dominant, "recent_count": len(recent_emotions),
            "emotion_breakdown": ecounts,
        },
        "recommendations": recommendations[:3],
        "generated_at": datetime.utcnow().isoformat(),
    }


# ══════════════════════════════════════════════════════════
# SPEECH ROUTER
# ══════════════════════════════════════════════════════════
speech_router = APIRouter(prefix="/speech", tags=["Speech"])


@speech_router.post("/tts")
async def text_to_speech(
    request: TTSRequest,
    speech_service: SpeechService = Depends(get_speech_service),
):
    result = await speech_service.text_to_speech(text=request.text, lang=request.lang, slow=request.slow)
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result.get("error", "TTS failed"))
    return result


@speech_router.post("/stt")
async def speech_to_text(
    audio: UploadFile = File(...),
    language: str = "en-US",
    use_whisper: bool = False,
    speech_service: SpeechService = Depends(get_speech_service),
):
    audio_data = await audio.read()
    ext = (audio.filename or "recording.wav").split(".")[-1].lower()
    return await speech_service.speech_to_text(
        audio_data=audio_data, audio_format=ext,
        language=language, use_whisper=use_whisper
    )
