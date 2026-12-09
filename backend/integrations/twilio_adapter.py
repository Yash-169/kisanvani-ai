import json
from typing import Any
from xml.sax.saxutils import escape


def build_incoming_twiml(public_host: str, caller_number: str) -> str:
    """Generate TwiML XML that connects an incoming call to the Media Streams WebSocket."""
    ws_url = f"wss://{public_host}/ws/telephony"
    safe_caller = escape(caller_number or "anonymous")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<Response>\n"
        "  <Connect>\n"
        f'    <Stream url="{escape(ws_url)}">\n'
        f'      <Parameter name="caller_number" value="{safe_caller}" />\n'
        "    </Stream>\n"
        "  </Connect>\n"
        "</Response>"
    )


def parse_twilio_frame(raw_text: str) -> dict[str, Any]:
    """Parse an inbound Twilio Media Streams JSON message."""
    return json.loads(raw_text)


def build_twilio_media_frame(stream_sid: str, mulaw_b64: str) -> str:
    """Build an outbound Twilio Media Streams audio frame."""
    return json.dumps(
        {
            "event": "media",
            "streamSid": stream_sid,
            "media": {"payload": mulaw_b64},
        }
    )


def build_twilio_clear_frame(stream_sid: str) -> str:
    """Build a Twilio clear frame to flush buffered audio on barge-in."""
    return json.dumps({"event": "clear", "streamSid": stream_sid})
