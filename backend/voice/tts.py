import edge_tts

VOICE_MAP = {
    "mr": "mr-IN-AarohiNeural",
    "hi": "hi-IN-SwaraNeural",
    "en": "en-IN-NeerjaNeural",
}


class TextToSpeech:
    """Zero-cost Indian neural TTS using edge-tts."""

    async def synthesize_mp3(self, text: str, language: str = "mr") -> bytes:
        """Synthesize text into MP3 bytes in Marathi, Hindi, or English."""
        clean_text = (text or "").strip()
        if not clean_text:
            return b""

        voice = VOICE_MAP.get(language, VOICE_MAP["mr"])
        communicate = edge_tts.Communicate(clean_text, voice=voice)
        audio_chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_chunks.append(chunk["data"])
        return b"".join(audio_chunks)
