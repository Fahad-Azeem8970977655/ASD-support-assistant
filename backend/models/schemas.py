"""
models/schemas.py
=================
Pydantic models for all API request/response validation.
Pydantic automatically validates data types, provides clear error messages,
and generates OpenAPI documentation automatically.
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ══════════════════════════════════════════════════════════════════
# ENUMS - Allowed values for key fields
# ══════════════════════════════════════════════════════════════════

class UserRole(str, Enum):
    PARENT = "parent"
    CHILD = "child"
    THERAPIST = "therapist"
    TEACHER = "teacher"
    GENERAL = "general"

class ASDLevel(str, Enum):
    LEVEL_1 = "level1"  # "High-functioning" / Requires support
    LEVEL_2 = "level2"  # Requires substantial support
    LEVEL_3 = "level3"  # Requires very substantial support

class EmotionLabel(str, Enum):
    JOY = "joy"
    SADNESS = "sadness"
    ANGER = "anger"
    FEAR = "fear"
    DISGUST = "disgust"
    SURPRISE = "surprise"
    NEUTRAL = "neutral"
    ANXIETY = "anxiety"
    FRUSTRATION = "frustration"

class ChatMode(str, Enum):
    GENERAL = "general"
    THERAPY = "therapy"
    SOCIAL_SKILLS = "social_skills"
    ROUTINE = "routine"
    BEHAVIORAL = "behavioral"
    RAG = "rag"


# ══════════════════════════════════════════════════════════════════
# USER PROFILE SCHEMAS
# ══════════════════════════════════════════════════════════════════

class UserProfileCreate(BaseModel):
    """Schema for creating a new user profile."""
    name: str = Field(..., min_length=1, max_length=100, description="User's name")
    role: UserRole = Field(UserRole.PARENT, description="User's role in the system")
    age: Optional[int] = Field(None, ge=2, le=100, description="Age in years")
    asd_level: Optional[ASDLevel] = Field(None, description="ASD support level (for child profiles)")
    interests: Optional[str] = Field(None, description="Comma-separated list of interests")
    triggers: Optional[str] = Field(None, description="Known sensory/behavioral triggers")
    communication_style: str = Field("verbal", description="verbal|non-verbal|AAC|mixed")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Alex",
                "role": "child",
                "age": 8,
                "asd_level": "level2",
                "interests": "dinosaurs, trains, minecraft",
                "triggers": "loud noises, unexpected changes",
                "communication_style": "verbal"
            }
        }

class UserProfileResponse(UserProfileCreate):
    """Schema for returning user profile data."""
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ══════════════════════════════════════════════════════════════════
# CHAT SCHEMAS
# ══════════════════════════════════════════════════════════════════

class ChatRequest(BaseModel):
    """Incoming chat message from the frontend."""
    session_id: str = Field(..., description="Unique session identifier")
    user_id: int = Field(..., description="User profile ID")
    message: str = Field(..., min_length=1, max_length=5000, description="User's message")
    mode: ChatMode = Field(ChatMode.GENERAL, description="Chat mode/type")
    use_rag: bool = Field(True, description="Whether to use RAG for this message")
    language: str = Field("en", description="Response language code")

    class Config:
        json_schema_extra = {
            "example": {
                "session_id": "sess_abc123",
                "user_id": 1,
                "message": "My son had a meltdown at school today. How can I help him?",
                "mode": "general",
                "use_rag": True
            }
        }

class EmotionResult(BaseModel):
    """Emotion detection result."""
    label: str
    score: float
    all_emotions: Dict[str, float] = Field(default_factory=dict)

class ChatResponse(BaseModel):
    """AI assistant response returned to frontend."""
    session_id: str
    message_id: int
    response: str
    emotion_detected: EmotionResult
    sources: List[Dict[str, Any]] = Field(default_factory=list, description="RAG sources used")
    suggestions: List[str] = Field(default_factory=list, description="Follow-up suggestions")
    mode: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class ChatHistoryResponse(BaseModel):
    """Chat history for a session."""
    session_id: str
    messages: List[Dict[str, Any]]
    total_messages: int


# ══════════════════════════════════════════════════════════════════
# RAG / DOCUMENT SCHEMAS
# ══════════════════════════════════════════════════════════════════

class DocumentUploadResponse(BaseModel):
    """Response after uploading a document."""
    document_id: int
    filename: str
    chunks_created: int
    indexed: bool
    message: str

class RAGQueryRequest(BaseModel):
    """Direct RAG query without chat context."""
    query: str = Field(..., min_length=5, description="Search query")
    top_k: int = Field(5, ge=1, le=20, description="Number of results to return")
    doc_type: Optional[str] = Field(None, description="Filter by document type")

class RAGResult(BaseModel):
    """Individual RAG search result."""
    content: str
    source: str
    page: Optional[int]
    score: float
    doc_type: str


# ══════════════════════════════════════════════════════════════════
# ROUTINE SCHEMAS
# ══════════════════════════════════════════════════════════════════

class RoutineRequest(BaseModel):
    """Request to generate a personalized routine."""
    user_id: int
    schedule_type: str = Field("daily", description="daily|morning|afternoon|evening|weekend")
    day_type: str = Field("school", description="school|home|weekend|therapy")
    notes: Optional[str] = Field(None, description="Additional context or preferences")

class RoutineActivity(BaseModel):
    """A single activity in a routine."""
    time: str           # "7:00 AM"
    activity: str       # "Morning hygiene"
    duration: int       # minutes
    visual_cue: str     # description of visual support
    transition_warning: Optional[str] = None
    sensory_note: Optional[str] = None

class RoutineResponse(BaseModel):
    """Generated daily routine."""
    user_id: int
    schedule_type: str
    activities: List[RoutineActivity]
    tips: List[str]
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ══════════════════════════════════════════════════════════════════
# EMOTION SCHEMAS
# ══════════════════════════════════════════════════════════════════

class EmotionAnalysisRequest(BaseModel):
    """Request to analyze emotion from text."""
    text: str = Field(..., min_length=1, description="Text to analyze")
    user_id: Optional[int] = None
    context: str = Field("chat", description="chat|voice|manual")

class EmotionHistoryResponse(BaseModel):
    """Emotion history for dashboard."""
    user_id: int
    emotions: List[Dict[str, Any]]
    dominant_emotion: str
    emotion_trend: str  # improving|stable|concerning
    period_days: int


# ══════════════════════════════════════════════════════════════════
# DASHBOARD SCHEMAS
# ══════════════════════════════════════════════════════════════════

class DashboardStats(BaseModel):
    """Main dashboard statistics."""
    user_id: int
    total_sessions: int
    total_messages: int
    dominant_emotion_7days: str
    activities_completed: int
    documents_uploaded: int
    last_active: Optional[datetime]
    progress_score: float  # 0-100
    recommendations: List[str]

class ActivityLogCreate(BaseModel):
    """Log a completed activity."""
    user_id: int
    activity_type: str
    activity_name: str
    duration_minutes: Optional[int] = None
    completed: bool = True
    notes: Optional[str] = None


# ══════════════════════════════════════════════════════════════════
# SPEECH SCHEMAS
# ══════════════════════════════════════════════════════════════════

class TTSRequest(BaseModel):
    """Text-to-Speech conversion request."""
    text: str = Field(..., max_length=1000, description="Text to convert to speech")
    lang: str = Field("en", description="Language code")
    slow: bool = Field(False, description="Slower speech for better comprehension")

class STTResponse(BaseModel):
    """Speech-to-Text conversion result."""
    text: str
    confidence: Optional[float]
    language: str


# ══════════════════════════════════════════════════════════════════
# SOCIAL SKILLS SCHEMAS
# ══════════════════════════════════════════════════════════════════

class SocialScenario(BaseModel):
    """A social skills practice scenario."""
    scenario_id: str
    title: str
    description: str
    difficulty: str  # beginner|intermediate|advanced
    skill_focus: str  # greeting|conversation|conflict|sharing|etc.
    age_range: str   # "5-8"|"8-12"|"12+"

class SocialSkillRequest(BaseModel):
    """Start a social skills practice session."""
    user_id: int
    session_id: str
    skill_name: str
    scenario_id: Optional[str] = None
    difficulty: str = "beginner"

# ── Generic response ───────────────────────────────────────────────────────────
class SuccessResponse(BaseModel):
    success: bool = True
    message: str
    data: Optional[Dict[str, Any]] = None

class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    detail: Optional[str] = None
