import io
from groq import AsyncGroq

from src.config import settings
from voice.audio_utils import pcm16_to_wav_bytes

LANG_MAP = {
    "marathi": "mr",
    "mr": "mr",
    "hindi": "hi",
    "hi": "hi",
    "english": "en",
    "en": "en",
}


def normalize_language(raw_lang: str | None, text: str = "") -> str:
    """Normalize Whisper language output into 'mr', 'hi', or 'en'."""
    if raw_lang:
        key = raw_lang.strip().lower()
        if key in LANG_MAP:
            return LANG_MAP[key]
    # Fallback heuristic for Marathi vs Hindi if Devanagari is present
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        marathi_markers = ("आहे", "माझ्या", "काय", "करू", "पाने", "कापसा", "शेतकरी", "नाही")
        if any(m in text for m in marathi_markers):
            return "mr"
        return "hi"
    return "en"


class SpeechToText:
    """Groq Whisper STT client supporting Marathi, Hindi, and English."""

    def __init__(self) -> None:
        self._client = AsyncGroq(api_key=settings.GROQ_API_KEY) if settings.GROQ_API_KEY else None

    async def transcribe(self, pcm16_bytes: bytes) -> dict[str, str]:
        """Transcribe 16kHz PCM16 audio and return {'text': ..., 'language': 'mr|hi|en'}."""
        if not pcm16_bytes or not self._client:
            return {"text": "", "language": "mr"}

        wav_bytes = pcm16_to_wav_bytes(pcm16_bytes, sample_rate=16000)
        audio_file = io.BytesIO(wav_bytes)
        audio_file.name = "utterance.wav"

        resp = await self._client.audio.transcriptions.create(
            file=audio_file,
            model="whisper-large-v3-turbo",
            response_format="verbose_json",
            prompt="Marathi, Hindi, and English agricultural conversation with Indian farmer.",
        )

        text = (getattr(resp, "text", "") or "").strip()
        raw_lang = getattr(resp, "language", None)
        lang = normalize_language(raw_lang, text)
        return {"text": text, "language": lang}
