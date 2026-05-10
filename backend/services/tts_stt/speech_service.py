"""
services/tts_stt/speech_service.py
=====================================
Speech Services: TTS and STT with safe lazy imports.
"""
import io
import logging
import base64
import asyncio
import tempfile
import os
from typing import Optional, Dict, Any
from core.config import settings

logger = logging.getLogger(__name__)


class SpeechService:
    def __init__(self):
        self._whisper_model = None
        logger.info("🎙️ SpeechService initialized")

    async def text_to_speech(self, text: str, lang: str = "en", slow: bool = False) -> Dict[str, Any]:
        try:
            if len(text) > 2000:
                text = text[:2000] + "..."
            loop = asyncio.get_event_loop()
            audio_data = await loop.run_in_executor(None, lambda: self._gtts(text, lang, slow))
            audio_b64 = base64.b64encode(audio_data).decode("utf-8")
            return {"audio_base64": audio_b64, "format": "mp3", "lang": lang, "success": True}
        except Exception as e:
            logger.error(f"TTS error: {e}")
            return {"audio_base64": None, "error": str(e), "success": False}

    def _gtts(self, text: str, lang: str, slow: bool) -> bytes:
        from gtts import gTTS
        tts = gTTS(text=text, lang=lang, slow=slow)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()

    async def speech_to_text(self, audio_data: bytes, audio_format: str = "wav",
                              language: str = "en-US", use_whisper: bool = False) -> Dict[str, Any]:
        try:
            if use_whisper:
                return await self._whisper(audio_data, audio_format)
            return await self._google_stt(audio_data, audio_format, language)
        except Exception as e:
            return {"text": "", "confidence": 0.0, "error": str(e), "success": False}

    async def _google_stt(self, audio_data: bytes, audio_format: str, language: str) -> Dict[str, Any]:
        import speech_recognition as sr
        loop = asyncio.get_event_loop()
        def recognize():
            recognizer = sr.Recognizer()
            with tempfile.NamedTemporaryFile(suffix=f".{audio_format}", delete=False) as tmp:
                tmp.write(audio_data)
                tmp_path = tmp.name
            try:
                with sr.AudioFile(tmp_path) as source:
                    recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = recognizer.record(source)
                text = recognizer.recognize_google(audio, language=language)
                return {"text": text, "confidence": 0.9, "success": True, "method": "google"}
            except sr.UnknownValueError:
                return {"text": "", "confidence": 0.0, "success": False, "error": "Speech not understood"}
            except Exception as e:
                return {"text": "", "confidence": 0.0, "success": False, "error": str(e)}
            finally:
                os.unlink(tmp_path)
        return await loop.run_in_executor(None, recognize)

    async def _whisper(self, audio_data: bytes, audio_format: str) -> Dict[str, Any]:
        loop = asyncio.get_event_loop()
        def transcribe():
            try:
                import whisper
            except ImportError:
                return {"text": "", "success": False, "error": "Install: pip install openai-whisper"}
            if self._whisper_model is None:
                self._whisper_model = whisper.load_model(settings.WHISPER_MODEL)
            with tempfile.NamedTemporaryFile(suffix=f".{audio_format}", delete=False) as tmp:
                tmp.write(audio_data)
                tmp_path = tmp.name
            try:
                result = self._whisper_model.transcribe(tmp_path)
                return {"text": result["text"].strip(), "confidence": 0.95, "success": True, "method": "whisper"}
            finally:
                os.unlink(tmp_path)
        return await loop.run_in_executor(None, transcribe)

    async def transcribe_from_base64(self, audio_base64: str, audio_format: str = "webm",
                                      language: str = "en-US") -> Dict[str, Any]:
        try:
            audio_bytes = base64.b64decode(audio_base64)
            return await self.speech_to_text(audio_bytes, audio_format, language)
        except Exception as e:
            return {"text": "", "success": False, "error": str(e)}


_speech_service: Optional[SpeechService] = None

def get_speech_service() -> SpeechService:
    global _speech_service
    if _speech_service is None:
        _speech_service = SpeechService()
    return _speech_service
