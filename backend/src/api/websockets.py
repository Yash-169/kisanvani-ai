import base64
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from integrations.twilio_adapter import (
    build_twilio_clear_frame,
    build_twilio_media_frame,
    parse_twilio_frame,
)
from src.services.call_manager import CallSessionHandler, dashboard_hub

ws_router = APIRouter()


@ws_router.websocket("/ws/dashboard")
async def dashboard_ws(ws: WebSocket) -> None:
    """Live event stream for the Judge/Admin React Dashboard."""
    await dashboard_hub.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        dashboard_hub.disconnect(ws)


@ws_router.websocket("/ws/telephony")
async def twilio_media_ws(ws: WebSocket) -> None:
    """Bidirectional Twilio Media Streams WebSocket (8kHz mu-law)."""
    await ws.accept()
    stream_sid: str = ""
    handler: CallSessionHandler | None = None

    async def send_audio(mulaw_bytes: bytes) -> None:
        if stream_sid and mulaw_bytes:
            b64 = base64.b64encode(mulaw_bytes).decode("ascii")
            await ws.send_text(build_twilio_media_frame(stream_sid, b64))

    async def clear_audio() -> None:
        if stream_sid:
            await ws.send_text(build_twilio_clear_frame(stream_sid))

    try:
        while True:
            raw = await ws.receive_text()
            frame = parse_twilio_frame(raw)
            event = frame.get("event")

            if event == "start":
                start_info = frame.get("start", {})
                stream_sid = start_info.get("streamSid", "")
                caller = (start_info.get("customParameters") or {}).get(
                    "caller_number", "anonymous"
                )
                handler = CallSessionHandler(
                    channel="twilio",
                    caller_number=caller,
                    send_audio_cb=send_audio,
                    clear_audio_cb=clear_audio,
                )
                await handler.start()

            elif event == "media" and handler:
                payload = (frame.get("media") or {}).get("payload", "")
                if payload:
                    await handler.handle_audio(base64.b64decode(payload))

            elif event == "stop":
                break
    except WebSocketDisconnect:
        pass
    finally:
        if handler:
            await handler.end()


@ws_router.websocket("/ws/simulator")
async def simulator_ws(ws: WebSocket) -> None:
    """Bidirectional Browser Keypad Phone Simulator WebSocket (16kHz PCM16)."""
    await ws.accept()
    handler: CallSessionHandler | None = None

    async def send_audio(pcm_bytes: bytes) -> None:
        if pcm_bytes:
            await ws.send_json(
                {
                    "type": "audio",
                    "data": base64.b64encode(pcm_bytes).decode("ascii"),
                }
            )

    async def clear_audio() -> None:
        await ws.send_json({"type": "clear_audio"})

    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            msg_type = msg.get("type")

            if msg_type == "start":
                if handler:
                    await handler.end()
                handler = CallSessionHandler(
                    channel="simulator",
                    caller_number=msg.get("phone_number", "+919876543210"),
                    send_audio_cb=send_audio,
                    clear_audio_cb=clear_audio,
                )
                await handler.start()

            elif msg_type == "audio" and handler:
                b64 = msg.get("data", "")
                if b64:
                    await handler.handle_audio(base64.b64decode(b64))

            elif msg_type == "text" and handler:
                await handler.handle_text_turn(
                    text=msg.get("text", ""),
                    language=msg.get("language"),
                )

            elif msg_type == "stop":
                break
    except WebSocketDisconnect:
        pass
    finally:
        if handler:
            await handler.end()
        try:
            await ws.send_json({"type": "call_ended"})
        except Exception:
            pass
