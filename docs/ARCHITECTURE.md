# System Architecture — KisanVani AI

This document details the technical architecture, audio processing pipeline, and WebSocket contracts for **KisanVani AI**, complementing [PROJECT_SPEC.md](file:///c:/Users/Yash%20Main/Desktop/BitFlare/AI%20Calling%20agent/PROJECT_SPEC.md).

---

## 1. End-to-End Component Diagram

```text
+-----------------------+         PSTN / SIP         +------------------------+
| Farmer Keypad Phone   | <------------------------> | Twilio Voice           |
+-----------------------+                            | (Media Streams WSS)    |
                                                     +-----------+------------+
                                                                 | 8kHz μ-law JSON
                                                                 v
+-----------------------+     16kHz PCM WebSocket    +------------------------+
| Judge Browser         | <------------------------> | FastAPI Backend        |
| (Simulator + Feed)    |     + /ws/dashboard JSON   | (call_manager.py)      |
+-----------------------+                            +-----------+------------+
                                                                 |
                      +------------------------------------------+------------------------------------------+
                      |                                          |                                          |
                      v                                          v                                          v
          +-----------------------+                 +------------------------+                 +------------------------+
          | Voice Pipeline        |                 | AI Agent & Tools       |                 | Persistence & Memory   |
          | - VAD / Barge-in      |                 | - Gemini 2.5 Flash     |                 | - SQLite (Farmers,     |
          | - Groq Whisper STT    |                 |   (Groq fallback)      |                 |   Calls, Transcripts)  |
          | - Edge-TTS (mr/hi/en) |                 | - ChromaDB Agri RAG    |                 | - memory_service.py    |
          +-----------------------+                 | - Open-Meteo Weather   |                 +------------------------+
                                                    | - Agmarknet Mandi API  |
                                                    +------------------------+
```

---

## 2. Audio Pipeline & Codec Normalization

Both entry channels feed into a single unified `CallManager` session:

| Channel | Ingress Format | Internal Format | Egress Format |
|---|---|---|---|
| **Twilio Media Streams** (`/ws/telephony`) | Base64 8kHz 8-bit μ-law (`mulaw`) | 16kHz 16-bit signed PCM (`pcm16`) | Base64 8kHz 8-bit μ-law (`mulaw`) |
| **Browser Phone Simulator** (`/ws/simulator`) | Binary/Base64 16kHz `pcm16` | 16kHz 16-bit signed PCM (`pcm16`) | Base64 16kHz `pcm16` (or MP3 chunk) |

### Turn-Taking & Barge-In Flow
1. **VAD (`voice/vad.py`)** monitors incoming 16kHz PCM16 frames (20ms–30ms windows).
2. **Barge-In:** If the agent is currently streaming TTS audio and VAD detects sustained human speech (>150ms), `CallManager` immediately:
   - Cancels the active TTS playback task.
   - Sends a `clear` event to Twilio (or `clear_audio` to the Browser Simulator) to flush buffered audio.
3. **End-of-Turn:** After ~600ms of silence following speech, the buffered PCM16 utterance is sent to **Groq Whisper (`whisper-large-v3-turbo`)**.
4. **TTS Output:** `edge-tts` generates MP3 bytes for the agent's reply → `audio_utils.py` decodes and resamples to 8kHz μ-law (Twilio) or 16kHz PCM16 (Simulator) and streams chunks back.

---

## 3. WebSocket Contracts

### `/ws/telephony` (Twilio Media Streams)
- **Inbound:** `start` (extracts `streamSid`, `callSid`, `customParameters.caller_number`), `media` (`payload` base64 μ-law), `stop`.
- **Outbound:** `media` (`streamSid`, `payload` base64 μ-law), `clear` (`streamSid` on barge-in).

### `/ws/simulator` (Browser Keypad Phone)
- **Inbound JSON / Binary:**
  - `{ "type": "start", "phone_number": "+919876543210" }`
  - `{ "type": "audio", "data": "<base64 pcm16>" }`
  - `{ "type": "stop" }`
- **Outbound JSON:**
  - `{ "type": "audio", "data": "<base64 pcm16>" }`
  - `{ "type": "clear_audio" }`
  - `{ "type": "call_ended" }`

### `/ws/dashboard` (Live Judge UI)
Server broadcasts JSON events to all connected dashboard clients:
- `{ "event": "call_started", "call_id": "...", "channel": "twilio|simulator", "caller_number": "...", "farmer": {...} }`
- `{ "event": "transcript_turn", "call_id": "...", "speaker": "farmer|agent", "text": "...", "language": "mr|hi|en", "timestamp": "..." }`
- `{ "event": "tool_called", "call_id": "...", "tool": "get_weather_forecast|get_mandi_prices|search_agri_knowledge", "args": {...}, "result_summary": "..." }`
- `{ "event": "profile_updated", "farmer": {...} }`
- `{ "event": "call_ended", "call_id": "...", "summary": "..." }`

---

## 4. AI Tool-Calling & Memory Lifecycle

1. **Pre-Call:** `memory_service.py` queries SQLite for `phone_number`. If found, injects farmer context (`name`, `district`, `crops`, `preferred_language`) into the system prompt so the agent greets them personally.
2. **During Call:** The LLM decides when to invoke tools:
   - `search_agri_knowledge(query, crop)` → Queries ChromaDB top-3 relevant advisories.
   - `get_weather_forecast(location)` → Geocodes village/district via Open-Meteo Geocoding API and fetches 3-day forecast.
   - `get_mandi_prices(crop, location)` → Queries Agmarknet (`data.gov.in`); on failure/empty result, falls back to `database/seeds/mandi_fallback.json`.
3. **Post-Call:** On hangup, `memory_service.py` runs a fast structured-extraction prompt over the call transcript to update `name`, `village`, `district`, `crops`, and `preferred_language` in SQLite, then emits `profile_updated` to the dashboard.
