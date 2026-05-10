"""
services/memory/chatbot_service.py
====================================
FIXED:
- Groq is now PRIMARY (free, no quota issues, fast)
- Gemini is secondary fallback
- Error message updated to be helpful for any LLM failure
- langchain_community.memory import replaced with SimpleMemory
- All LangChain imports updated for 0.2+
- Singleton pattern maintained
"""

import logging
from typing import Optional, Dict, Any, List
from datetime import datetime

from langchain_core.messages import HumanMessage, AIMessage

from core.config import settings
from core.prompts import (
    get_chat_prompt,
    ROUTINE_GENERATOR_PROMPT,
    SOCIAL_SKILLS_PROMPT,
    BEHAVIORAL_GUIDANCE_PROMPT,
    SUMMARY_PROMPT
)
from services.rag.rag_service import RAGService
from services.emotion.emotion_service import EmotionService

logger = logging.getLogger(__name__)


class SimpleMemory:
    """
    Lightweight conversation memory that works with ALL LangChain versions.
    Stores last k message pairs as HumanMessage/AIMessage objects.
    No deprecated imports needed.
    """
    def __init__(self, k: int = 15):
        self.k = k
        self.messages: List = []

    def add_user_message(self, content: str):
        self.messages.append(HumanMessage(content=content))
        self._trim()

    def add_ai_message(self, content: str):
        self.messages.append(AIMessage(content=content))
        self._trim()

    def _trim(self):
        """Keep only last k*2 messages (k pairs)."""
        max_msgs = self.k * 2
        if len(self.messages) > max_msgs:
            self.messages = self.messages[-max_msgs:]

    def clear(self):
        self.messages = []

    def get_messages(self) -> List:
        return self.messages


class ChatbotService:
    """
    Main chatbot service.
    Priority: Groq (FREE) → Gemini (FREE) → Ollama (Local) → OpenAI (Paid)
    """

    def __init__(self, rag_service: RAGService, emotion_service: EmotionService):
        self.rag_service = rag_service
        self.emotion_service = emotion_service
        self.llm = self._initialize_llm()
        # session_id -> SimpleMemory
        self._memories: Dict[str, SimpleMemory] = {}
        # session_id -> user profile dict
        self._profiles: Dict[str, Dict[str, Any]] = {}
        logger.info("✅ ChatbotService initialized successfully")

    def _initialize_llm(self):
        """
        Initialize LLM with priority:
        1. Groq   (FREE, fast, no daily quota) ← PRIMARY
        2. Gemini (FREE but has daily quota)
        3. Ollama (Local FREE)
        4. OpenAI (Paid fallback)
        """

        # ── Option 1: Groq (FREE, fastest, no daily quota) ─────────
        groq_key = getattr(settings, "GROQ_API_KEY", "")
        use_groq  = getattr(settings, "USE_GROQ", False)

        if use_groq and groq_key and groq_key not in ("your_groq_key_here", "", "dummy-not-needed"):
            try:
                from langchain_groq import ChatGroq
                model = getattr(settings, "GROQ_MODEL", "llama-3.3-70b-versatile")
                logger.info(f"🆓 Using FREE Groq: {model}")
                return ChatGroq(
                    model=model,
                    groq_api_key=groq_key,
                    temperature=settings.TEMPERATURE,
                    max_tokens=settings.MAX_TOKENS,
                )
            except Exception as e:
                logger.error(f"❌ Groq init failed: {e}")

        # ── Option 2: Google Gemini (FREE but daily quota limit) ────
        gemini_key = getattr(settings, "GEMINI_API_KEY", "")
        use_gemini  = getattr(settings, "USE_GEMINI", False)

        if use_gemini and gemini_key and gemini_key not in ("your_gemini_api_key_here", "", "dummy-not-needed"):
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
                model = getattr(settings, "GEMINI_MODEL", "gemini-2.0-flash")
                logger.info(f"🆓 Using FREE Google Gemini: {model}")
                return ChatGoogleGenerativeAI(
                    model=model,
                    google_api_key=gemini_key,
                    temperature=settings.TEMPERATURE,
                    max_output_tokens=settings.MAX_TOKENS,
                    convert_system_message_to_human=True,
                )
            except Exception as e:
                logger.error(f"❌ Gemini init failed: {e}")

        # ── Option 3: Ollama (Local FREE) ───────────────────────────
        use_local = getattr(settings, "USE_LOCAL_LLM", False)
        if use_local:
            try:
                from langchain_community.chat_models import ChatOllama
                ollama_model = getattr(settings, "OLLAMA_MODEL", "llama3")
                ollama_url   = getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")
                logger.info(f"🦙 Using local Ollama: {ollama_model}")
                return ChatOllama(
                    model=ollama_model,
                    base_url=ollama_url,
                    temperature=settings.TEMPERATURE,
                )
            except Exception as e:
                logger.error(f"❌ Ollama init failed: {e}")

        # ── Option 4: OpenAI (Paid fallback) ────────────────────────
        logger.warning("⚠️  No free LLM configured! Falling back to OpenAI (paid).")
        logger.warning("   → Set USE_GROQ=true and GROQ_API_KEY in your .env for free usage.")
        from langchain_openai import ChatOpenAI
        openai_model = getattr(settings, "OPENAI_MODEL", "gpt-3.5-turbo")
        logger.info(f"🤖 Using OpenAI: {openai_model}")
        return ChatOpenAI(
            model=openai_model,
            openai_api_key=settings.OPENAI_API_KEY,
            temperature=settings.TEMPERATURE,
            max_tokens=settings.MAX_TOKENS,
        )

    def _get_memory(self, session_id: str) -> SimpleMemory:
        """Get or create SimpleMemory for a session."""
        if session_id not in self._memories:
            self._memories[session_id] = SimpleMemory(k=settings.MAX_MEMORY_TURNS)
            logger.info(f"🧠 New memory created for session: {session_id}")
        return self._memories[session_id]

    def _format_profile(self, profile: Dict[str, Any]) -> str:
        if not profile:
            return "General user"
        parts = []
        if profile.get("name"):      parts.append(f"Name: {profile['name']}")
        if profile.get("age"):       parts.append(f"Age: {profile['age']}")
        if profile.get("asd_level"): parts.append(f"ASD Level: {profile['asd_level']}")
        if profile.get("interests"): parts.append(f"Interests: {profile['interests']}")
        if profile.get("triggers"):  parts.append(f"Triggers: {profile['triggers']}")
        return " | ".join(parts) if parts else "General user"

    async def chat(
        self,
        session_id: str,
        user_message: str,
        mode: str = "general",
        role: str = "parent",
        use_rag: bool = True,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Main chat method — processes message and returns AI response."""
        try:
            # Memory
            memory = self._get_memory(session_id)
            if user_profile:
                self._profiles[session_id] = user_profile
            profile = self._profiles.get(session_id, {})

            # Emotion detection
            emotion_result = await self.emotion_service.analyze_text(user_message)

            # RAG retrieval
            sources = []
            context = "No reference documents available."
            if use_rag:
                try:
                    relevant_docs = self.rag_service.retrieve(user_message, k=settings.RETRIEVAL_K)
                    if relevant_docs:
                        context = self.rag_service.format_context(relevant_docs)
                        sources = [
                            {
                                "source":    doc.metadata.get("source", "Unknown"),
                                "page":      doc.metadata.get("page_number"),
                                "relevance": doc.metadata.get("relevance_score", 0),
                                "excerpt":   doc.page_content[:150] + "...",
                            }
                            for doc in relevant_docs
                        ]
                except Exception as rag_err:
                    logger.warning(f"RAG retrieval failed (non-fatal): {rag_err}")

            # Select prompt template
            if mode == "social_skills":
                prompt = SOCIAL_SKILLS_PROMPT
            elif mode == "behavioral":
                prompt = BEHAVIORAL_GUIDANCE_PROMPT
            else:
                prompt = get_chat_prompt(role)

            profile_str = self._format_profile(profile)

            # Build input vars
            input_vars = {
                "input":        user_message,
                "context":      context,
                "emotion":      f"{emotion_result['label']} ({emotion_result['score']:.2f})",
                "user_profile": profile_str,
                "history":      memory.get_messages(),
            }
            if mode == "social_skills":
                input_vars.update({"skill_name": "Social Interaction", "difficulty": "beginner"})
            elif mode == "behavioral":
                input_vars.update({"behavior": user_message, "setting": "home"})

            # Call LLM
            formatted_prompt = prompt.format_messages(**input_vars)
            ai_response = await self.llm.ainvoke(formatted_prompt)
            response_text = ai_response.content

            # Update memory
            memory.add_user_message(user_message)
            memory.add_ai_message(response_text)

            return {
                "response":         response_text,
                "emotion_detected": emotion_result,
                "sources":          sources,
                "suggestions":      self._suggestions(mode, role, emotion_result["label"]),
                "mode":             mode,
                "context_used":     bool(sources),
            }

        except Exception as e:
            logger.error(f"❌ Chat error: {e}", exc_info=True)

            # Provide a helpful error message based on the error type
            error_str = str(e)
            if "quota" in error_str.lower() or "429" in error_str:
                user_msg = "API quota exceeded. Please wait a moment and try again, or switch to Groq in your .env file."
            elif "api_key" in error_str.lower() or "auth" in error_str.lower():
                user_msg = "API key issue. Please check your GROQ_API_KEY or GEMINI_API_KEY in the .env file."
            elif "not found" in error_str.lower() or "404" in error_str:
                user_msg = "AI model not found. Please check the model name in your .env file."
            else:
                user_msg = f"I had trouble responding. Error: {error_str[:100]}"

            return {
                "response":         user_msg,
                "emotion_detected": {"label": "neutral", "score": 1.0, "all_emotions": {}},
                "sources":          [],
                "suggestions":      ["Check your API key in .env", "Restart the backend server"],
                "mode":             mode,
                "context_used":     False,
                "error":            error_str,
            }

    def _suggestions(self, mode: str, role: str, emotion: str) -> List[str]:
        base = {
            "parent":    ["How do I handle meltdowns?", "Create a morning routine", "What therapies help?"],
            "therapist": ["Evidence-based interventions", "Help me write an IEP goal", "Latest ASD research"],
            "child":     ["Let's practice saying hello! 👋", "Play a feelings game? 🎮", "Make a fun schedule 📅"],
            "teacher":   ["Classroom accommodations", "Create a social story", "Sensory-friendly classroom tips"],
            "general":   ["Tell me about ASD support", "Help me create a visual schedule", "What are calming techniques?"],
        }
        emotion_tips = {
            "sadness":     ["I'm here to listen. Want to talk more?"],
            "anger":       ["Let's take a breath. What's bothering you most?"],
            "anxiety":     ["Would grounding exercises help right now?"],
            "frustration": ["Let's break this into small steps"],
        }
        result = base.get(role, base["general"])[:2]
        if emotion in emotion_tips:
            result.extend(emotion_tips[emotion][:1])
        return result[:3]

    async def generate_routine(self, profile: Dict[str, Any], schedule_type: str = "daily", notes: str = "") -> str:
        prompt_input = {
            "child_name":          profile.get("name", "your child"),
            "age":                 profile.get("age", "unknown"),
            "asd_level":           profile.get("asd_level", "not specified"),
            "interests":           profile.get("interests", "general activities"),
            "triggers":            profile.get("triggers", "none specified"),
            "day_type":            schedule_type,
            "communication_style": profile.get("communication_style", "verbal"),
            "schedule_type":       schedule_type,
            "notes":               notes or "Standard routine",
        }
        formatted = ROUTINE_GENERATOR_PROMPT.format_messages(**prompt_input)
        response = await self.llm.ainvoke(formatted)
        return response.content

    async def summarize_session(self, session_id: str) -> str:
        memory = self._memories.get(session_id)
        if not memory or not memory.get_messages():
            return "No session data available."
        formatted = "\n".join([
            f"{'User' if isinstance(m, HumanMessage) else 'ARIA'}: {m.content[:200]}"
            for m in memory.get_messages()[-20:]
        ])
        summary_prompt = SUMMARY_PROMPT.format(messages=formatted)
        response = await self.llm.ainvoke([HumanMessage(content=summary_prompt)])
        return response.content

    def clear_session(self, session_id: str):
        self._memories.pop(session_id, None)
        self._profiles.pop(session_id, None)
        logger.info(f"🧹 Cleared session: {session_id}")

    def get_memory_stats(self, session_id: str) -> Dict[str, Any]:
        memory = self._memories.get(session_id)
        if not memory:
            return {"messages": 0, "session_active": False}
        return {
            "messages":       len(memory.get_messages()),
            "session_active": True,
            "turns":          len(memory.get_messages()) // 2,
        }
