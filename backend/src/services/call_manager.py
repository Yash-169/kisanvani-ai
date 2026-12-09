import asyncio
import base64
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable
from fastapi import WebSocket

from ai.agent import AgriAgent
from ai.prompts import build_greeting
from src.db.database import AsyncSessionLocal
from src.db.models import CallSession, TranscriptTurn
from src.services.memory_service import (
    extract_and_update_farmer,
    farmer_to_dict,
    get_or_create_farmer,
)
from voice.audio_utils import (
    mp3_bytes_to_pcm16,
    mulaw_to_pcm16_16k,
    pcm16_16k_to_mulaw,
)
from voice.stt import SpeechToText
from voice.tts import TextToSpeech
from voice.vad import EnergyVAD


class DashboardHub:
    """Broadcasts live call events to all connected Judge Dashboard clients."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)

    async def broadcast(self, payload: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in list(self._clients):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)


dashboard_hub = DashboardHub()


class CallSessionHandler:
    """Handles a single voice call over Twilio or the Browser Phone Simulator."""

    def __init__(
        self,
        channel: str,
        caller_number: str,
        send_audio_cb: Callable[[bytes], Awaitable[None]],
        clear_audio_cb: Callable[[], Awaitable[None]],
    ) -> None:
        self.channel = channel
        self.caller_number = caller_number or "anonymous"
        self.send_audio_cb = send_audio_cb
        self.clear_audio_cb = clear_audio_cb

        self.vad = EnergyVAD()
        self.stt = SpeechToText()
        self.tts = TextToSpeech()
        self.agent = AgriAgent()

        self.call_id: str | None = None
        self.farmer_dict: dict[str, Any] | None = None
        self.active_language: str = "mr"
        self.history: list[dict[str, str]] = []
        self._tts_task: asyncio.Task[None] | None = None
        self._processing_lock = asyncio.Lock()

    async def start(self) -> None:
        async with AsyncSessionLocal() as db:
            farmer = await get_or_create_farmer(db, self.caller_number)
            self.farmer_dict = farmer_to_dict(farmer)
            self.active_language = farmer.preferred_language or "mr"

            call = CallSession(
                farmer_id=farmer.id,
                channel=self.channel,
                caller_number=self.caller_number,
                detected_language=self.active_language,
            )
            db.add(call)
            await db.commit()
            await db.refresh(call)
            self.call_id = call.id

        await dashboard_hub.broadcast(
            {
                "event": "call_started",
                "call_id": self.call_id,
                "channel": self.channel,
                "caller_number": self.caller_number,
                "farmer": self.farmer_dict,
            }
        )

        greeting = build_greeting(self.farmer_dict, self.active_language)
        await self._log_and_speak(greeting, self.active_language)

    async def handle_audio(self, raw_audio: bytes) -> None:
        """Ingest raw audio (8k mu-law for Twilio, 16k PCM16 for Simulator)."""
        pcm16 = (
            mulaw_to_pcm16_16k(raw_audio) if self.channel == "twilio" else raw_audio
        )
        agent_speaking = self._tts_task is not None and not self._tts_task.done()
        vad_event = self.vad.process_chunk(pcm16, agent_speaking=agent_speaking)

        if vad_event.barge_in:
            await self.cancel_tts()

        if vad_event.utterance_pcm:
            asyncio.create_task(self._process_utterance(vad_event.utterance_pcm))

    async def handle_text_turn(self, text: str, language: str | None = None) -> None:
        """Allow direct text input in simulator for quick testing without a mic."""
        if not text.strip():
            return
        async with self._processing_lock:
            lang = language or self.active_language
            self.active_language = lang
            await self._record_turn("farmer", text.strip(), lang)
            await self._generate_and_speak(text.strip(), lang)

    async def cancel_tts(self) -> None:
        if self._tts_task and not self._tts_task.done():
            self._tts_task.cancel()
            try:
                await self._tts_task
            except asyncio.CancelledError:
                pass
        await self.clear_audio_cb()

    async def _process_utterance(self, pcm16: bytes) -> None:
        async with self._processing_lock:
            stt_res = await self.stt.transcribe(pcm16)
            text = stt_res.get("text", "").strip()
            lang = stt_res.get("language", self.active_language)
            if not text:
                return

            self.active_language = lang
            await self._record_turn("farmer", text, lang)
            await self._generate_and_speak(text, lang)

    async def _generate_and_speak(self, user_text: str, lang: str) -> None:
        async def on_tool(tool_name: str, args: dict[str, Any], result_summary: str) -> None:
            await dashboard_hub.broadcast(
                {
                    "event": "tool_called",
                    "call_id": self.call_id,
                    "tool": tool_name,
                    "args": args,
                    "result_summary": result_summary,
                }
            )

        reply = await self.agent.respond(
            user_text=user_text,
            language=lang,
            history=self.history,
            farmer=self.farmer_dict,
            on_tool_call=on_tool,
        )
        await self._log_and_speak(reply, lang)

    async def _log_and_speak(self, text: str, lang: str) -> None:
        await self._record_turn("agent", text, lang)
        await self.cancel_tts()
        self._tts_task = asyncio.create_task(self._stream_tts(text, lang))

    async def _stream_tts(self, text: str, lang: str) -> None:
        try:
            mp3_bytes = await self.tts.synthesize_mp3(text, lang)
            pcm16 = mp3_bytes_to_pcm16(mp3_bytes, target_rate=16000)
            if not pcm16:
                return
            out_bytes = (
                pcm16_16k_to_mulaw(pcm16) if self.channel == "twilio" else pcm16
            )
            chunk_size = 160 if self.channel == "twilio" else 3200  # ~20ms twilio / ~100ms sim
            for idx in range(0, len(out_bytes), chunk_size):
                await self.send_audio_cb(out_bytes[idx : idx + chunk_size])
                await asyncio.sleep(0.018 if self.channel == "twilio" else 0.04)
        except asyncio.CancelledError:
            raise
        except Exception:
            pass

    async def _record_turn(self, speaker: str, text: str, lang: str) -> None:
        self.history.append({"speaker": speaker, "text": text})
        ts = datetime.now(timezone.utc).isoformat()
        if self.call_id:
            async with AsyncSessionLocal() as db:
                db.add(
                    TranscriptTurn(
                        call_id=self.call_id,
                        speaker=speaker,
                        text=text,
                        language=lang,
                    )
                )
                await db.commit()

        await dashboard_hub.broadcast(
            {
                "event": "transcript_turn",
                "call_id": self.call_id,
                "speaker": speaker,
                "text": text,
                "language": lang,
                "timestamp": ts,
            }
        )

    async def end(self) -> None:
        await self.cancel_tts()
        summary = "Call ended."
        if self.call_id:
            async with AsyncSessionLocal() as db:
                farmer = await get_or_create_farmer(db, self.caller_number)
                farmer, summary = await extract_and_update_farmer(
                    db, farmer, self.history, self.active_language
                )
                self.farmer_dict = farmer_to_dict(farmer)

                call = await db.get(CallSession, self.call_id)
                if call:
                    call.detected_language = self.active_language
                    call.summary = summary
                    call.ended_at = datetime.now(timezone.utc)
                    await db.commit()

        await dashboard_hub.broadcast(
            {
                "event": "profile_updated",
                "farmer": self.farmer_dict,
            }
        )
        await dashboard_hub.broadcast(
            {
                "event": "call_ended",
                "call_id": self.call_id,
                "summary": summary,
            }
        )
