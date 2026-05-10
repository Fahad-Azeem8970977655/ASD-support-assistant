"""
services/emotion/emotion_service.py
=====================================
Emotion detection service.
FIXED: All imports are lazy (inside functions) to prevent
       import-time failures from blocking router registration.
"""

import logging
from typing import Dict, Any, Optional, List
import asyncio

logger = logging.getLogger(__name__)


class EmotionService:
    """Multi-model emotion detection with safe lazy loading."""

    EMOTION_RESPONSES = {
        "joy":         {"tone": "celebratory",   "prefix": "I'm so glad to hear that! ",        "color": "#4CAF50", "emoji": "😊"},
        "sadness":     {"tone": "empathetic",     "prefix": "I can hear that this is hard. ",    "color": "#2196F3", "emoji": "💙"},
        "anger":       {"tone": "de-escalating",  "prefix": "Your feelings make sense. ",        "color": "#F44336", "emoji": "😤"},
        "fear":        {"tone": "reassuring",     "prefix": "It's okay to feel scared. ",        "color": "#FF9800", "emoji": "😰"},
        "disgust":     {"tone": "understanding",  "prefix": "I understand. That sounds hard. ",  "color": "#9C27B0", "emoji": "😟"},
        "surprise":    {"tone": "curious",        "prefix": "Wow, that's unexpected! ",          "color": "#00BCD4", "emoji": "😮"},
        "neutral":     {"tone": "warm",           "prefix": "",                                  "color": "#607D8B", "emoji": "😐"},
        "anxiety":     {"tone": "calming",        "prefix": "Let's take this one step at a time. ", "color": "#FF9800", "emoji": "😟"},
        "frustration": {"tone": "validating",     "prefix": "I understand your frustration. ",   "color": "#FF5722", "emoji": "😤"},
    }

    def __init__(self):
        self._transformer_pipeline = None
        self._vader_analyzer = None
        self._models_loaded = False
        logger.info("⚡ EmotionService created (lazy loading)")

    def _load_models(self):
        """Load models once on first use."""
        if self._models_loaded:
            return

        # Try HuggingFace transformer
        try:
            from transformers import pipeline
            self._transformer_pipeline = pipeline(
                task="text-classification",
                model="j-hartmann/emotion-english-distilroberta-base",
                top_k=None,
                device=-1,
            )
            logger.info("✅ Emotion transformer model loaded")
        except Exception as e:
            logger.warning(f"Transformer model not loaded: {e} — using VADER fallback")

        # Always load VADER as fallback
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
            self._vader_analyzer = SentimentIntensityAnalyzer()
            logger.info("✅ VADER analyzer loaded")
        except Exception as e:
            logger.warning(f"VADER not available: {e}")

        self._models_loaded = True

    async def analyze_text(self, text: str) -> Dict[str, Any]:
        """Analyze emotion from text. Always returns a valid result."""
        if not self._models_loaded:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self._load_models)

        text = text.strip()
        if not text:
            return self._neutral_result()

        # Try transformer
        if self._transformer_pipeline:
            try:
                result = await self._analyze_transformer(text)
                result["method"] = "transformer"
                return result
            except Exception as e:
                logger.warning(f"Transformer analysis failed: {e}")

        # Try VADER
        if self._vader_analyzer:
            result = self._analyze_vader(text)
            result["method"] = "vader"
            return result

        return self._neutral_result()

    async def _analyze_transformer(self, text: str) -> Dict[str, Any]:
        loop = asyncio.get_event_loop()
        truncated = text[:512]
        results = await loop.run_in_executor(
            None, lambda: self._transformer_pipeline(truncated)
        )
        all_emotions = {}
        top = {"label": "neutral", "score": 0.0}
        for item in results[0]:
            label = item["label"].lower()
            score = round(float(item["score"]), 4)
            all_emotions[label] = score
            if score > top["score"]:
                top = {"label": label, "score": score}

        emotion = self._normalize(top["label"])
        return {
            "label":          emotion,
            "score":          top["score"],
            "all_emotions":   all_emotions,
            "sentiment":      self._sentiment(emotion),
            "tone_guidance":  self.EMOTION_RESPONSES.get(emotion, {}).get("tone", "neutral"),
            "response_prefix":self.EMOTION_RESPONSES.get(emotion, {}).get("prefix", ""),
            "color":          self.EMOTION_RESPONSES.get(emotion, {}).get("color", "#607D8B"),
            "emoji":          self.EMOTION_RESPONSES.get(emotion, {}).get("emoji", "😐"),
        }

    def _analyze_vader(self, text: str) -> Dict[str, Any]:
        scores = self._vader_analyzer.polarity_scores(text)
        compound = scores["compound"]

        anxiety_words = ["worried", "anxious", "nervous", "scared", "afraid", "panic", "stress"]
        frustration_words = ["frustrated", "upset", "tired of", "can't handle", "too much", "exhausted"]

        if any(w in text.lower() for w in anxiety_words):
            emotion, confidence = "anxiety", 0.75
        elif any(w in text.lower() for w in frustration_words):
            emotion, confidence = "frustration", 0.72
        elif compound >= 0.5:
            emotion, confidence = "joy", compound
        elif compound <= -0.5:
            emotion, confidence = "sadness", abs(compound)
        elif compound <= -0.2:
            emotion, confidence = "frustration", abs(compound)
        else:
            emotion, confidence = "neutral", scores["neu"]

        return {
            "label":          emotion,
            "score":          round(confidence, 4),
            "all_emotions":   {"positive": scores["pos"], "neutral": scores["neu"], "negative": scores["neg"]},
            "sentiment":      self._sentiment(emotion),
            "tone_guidance":  self.EMOTION_RESPONSES.get(emotion, {}).get("tone", "neutral"),
            "response_prefix":self.EMOTION_RESPONSES.get(emotion, {}).get("prefix", ""),
            "color":          self.EMOTION_RESPONSES.get(emotion, {}).get("color", "#607D8B"),
            "emoji":          self.EMOTION_RESPONSES.get(emotion, {}).get("emoji", "😐"),
        }

    def _normalize(self, label: str) -> str:
        mapping = {"joy": "joy", "sadness": "sadness", "anger": "anger",
                   "fear": "fear", "disgust": "disgust", "surprise": "surprise",
                   "neutral": "neutral", "happy": "joy", "unhappy": "sadness"}
        return mapping.get(label.lower(), "neutral")

    def _sentiment(self, emotion: str) -> str:
        positive = {"joy", "surprise"}
        negative = {"sadness", "anger", "fear", "disgust", "anxiety", "frustration"}
        return "positive" if emotion in positive else "negative" if emotion in negative else "neutral"

    def _neutral_result(self) -> Dict[str, Any]:
        return {
            "label": "neutral", "score": 1.0, "all_emotions": {"neutral": 1.0},
            "sentiment": "neutral", "tone_guidance": "warm",
            "response_prefix": "", "color": "#607D8B", "emoji": "😐", "method": "default",
        }

    def analyze_emotion_trend(self, emotion_history: List[Dict]) -> Dict[str, Any]:
        if not emotion_history:
            return {"trend": "no_data", "dominant": "neutral", "concerns": []}
        counts: Dict[str, int] = {}
        for r in emotion_history:
            e = r.get("emotion", "neutral")
            counts[e] = counts.get(e, 0) + 1
        dominant = max(counts, key=counts.get)
        negative = ["sadness", "anger", "fear", "anxiety", "frustration"]
        neg_count = sum(counts.get(e, 0) for e in negative)
        total = len(emotion_history)
        neg_ratio = neg_count / total if total > 0 else 0
        concerns = []
        if neg_ratio > 0.7:
            concerns.append("High frequency of negative emotions detected")
        if counts.get("anger", 0) > total * 0.3:
            concerns.append("Frequent anger episodes — consider behavioral support")
        if counts.get("anxiety", 0) > total * 0.4:
            concerns.append("Elevated anxiety levels — sensory audit recommended")
        trend = "concerning" if neg_ratio > 0.6 else "improving" if neg_ratio < 0.3 else "stable"
        return {"trend": trend, "dominant": dominant, "emotion_counts": counts,
                "negative_ratio": round(neg_ratio, 2), "concerns": concerns, "total_analyzed": total}


_emotion_service: Optional[EmotionService] = None

def get_emotion_service() -> EmotionService:
    global _emotion_service
    if _emotion_service is None:
        _emotion_service = EmotionService()
    return _emotion_service
