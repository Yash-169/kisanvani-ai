# PROJECT_SPEC.md — KisanVani AI (Voice-First AI Agricultural Calling Agent)

> **Document Purpose:** Complete, self-contained technical and product specification for the coding agent. Follow this specification strictly when implementing the MVP. Do not silently alter major architecture, stack, or scope decisions.

---

## 1. Project Overview

**Project Name:** KisanVani AI (Voice-First Agricultural Calling Agent)  
**Hackathon Timeline:** 1 Month  
**Target Budget:** $0 (100% Free-Tier & Open-Source Stack)  
**Target Region & Languages:** India — **Marathi (`mr-IN`)**, **Hindi (`hi-IN`)**, and **English (`en-IN`)**

### Problem Statement
Millions of farmers remain excluded from modern agricultural consulting because existing AgriTech solutions rely on smartphones, mobile data, and text-heavy interfaces. Many farmers use basic keypad phones and face barriers with formal reading, writing, and digital navigation, leaving them without timely guidance during crop disease outbreaks, weather shifts, or market price fluctuations.

### Solution Summary
A **24/7 voice-first AI agricultural consultant** accessible over a **regular phone call**. A farmer dials a single phone number from any device (including basic keypad phones) with zero apps, internet, or literacy required. The AI agent holds natural, two-way spoken conversations in **Marathi, Hindi, or English**, diagnoses crop problems using an agricultural knowledge base, checks live local weather and Mandi (market) prices, and remembers the farmer's profile across calls.

For the hackathon demonstration, the system also includes a **Live Judge/Admin Web Dashboard** showing real-time call transcripts, detected language, farmer memory, and tool calls, plus a **Browser Keypad Phone Simulator** as a zero-dependency demo fallback.

---

## 2. Goals & Success Criteria

1. **Zero-Barrier Access:** A user can complete a full diagnostic farming conversation over a regular phone call (Twilio Free Trial PSTN) or the Browser Phone Simulator.
2. **Multilingual Fluency:** Seamless speech recognition, reasoning, and natural Indian-accented voice synthesis in **Marathi**, **Hindi**, and **English** (including automatic language detection/switching).
3. **Actionable, Grounded Advice:** Responses combine conversational AI with retrieved agricultural advisories (RAG), live weather forecasts, and live/fallback Mandi crop prices.
4. **Persistent Caller Memory:** Returning callers are recognized by phone number; their name, village/district, and crops are recalled automatically.
5. **Live Demo Visibility:** Judges can watch the conversation unfold in real time on the Web Dashboard.

---

## 3. Target Users & User Journeys

### Primary User: Rural / Smallholder Farmer (Keypad Phone User)
- **Profile:** Uses a 2G/4G basic keypad phone; comfortable speaking Marathi, Hindi, or basic English; may have limited reading/digital literacy.
- **Journey:**
  1. Dials the toll-free/helpline number from their keypad phone.
  2. Hears a warm greeting in Marathi/Hindi/English (or personalized greeting if returning caller).
  3. Speaks naturally about a problem (e.g., *"माझ्या कापसाच्या पानांवर पिवळे डाग पडले आहेत"* / *"मेरे गेहूं में कीड़ा लगा है, और आज मौसम कैसा रहेगा?"* / *"What is the onion price in Nashik mandi today?"*).
  4. Agent asks clarifying questions if needed, invokes Weather / Mandi / Agri-RAG tools, and responds in simple, jargon-free spoken language.
  5. Can interrupt (barge-in) naturally if they want to clarify or ask a follow-up.
  6. Hangs up; the system updates their farmer profile (name, location, crops) for future calls.

### Secondary User: Hackathon Judge / Agri-Extension Observer
- **Profile:** Evaluates the system during the hackathon demo.
- **Journey:**
  1. Opens the **Live Judge Dashboard** in a browser.
  2. Either dials the Twilio number from a verified phone or clicks **"Start Simulated Call"** on the Browser Keypad Phone Simulator.
  3. Watches live streaming transcripts, detected language badge (`MR` / `HI` / `EN`), tool execution cards (Weather, Mandi, Agri-RAG), and the Farmer Memory card update in real time.

---

## 4. Requirements

### Functional Requirements
- **FR-1 (Telephony Call Handling):** Accept incoming PSTN calls via Twilio Voice webhook (`POST /api/telephony/incoming`) and establish bidirectional audio streaming over WebSockets (`/ws/telephony`).
- **FR-2 (Browser Phone Simulator):** Provide a WebSocket-based browser audio client (`/ws/simulator`) in the React dashboard that streams microphone audio and plays AI responses through the exact same voice pipeline.
- **FR-3 (Multilingual STT & Language Detection):** Transcribe incoming speech and detect language (`mr`, `hi`, `en`) per utterance using Groq Whisper (`whisper-large-v3-turbo`).
- **FR-4 (Turn Detection & Barge-In):** Detect end-of-speech using VAD and immediately cancel/flush outgoing TTS audio if the caller starts speaking mid-response.
- **FR-5 (Conversational AI Agent with Tools):** Use an LLM (Google Gemini 2.5 Flash primary, Groq Llama 3.3 70B fallback) with function calling for:
  - `search_agri_knowledge(query, crop)` — ChromaDB RAG over curated Indian crop/pest/soil advisories.
  - `get_weather_forecast(location)` — Live forecast + farming-relevant rain/temperature summary via Open-Meteo.
  - `get_mandi_prices(crop, location)` — Live Mandi prices via Agmarknet (`data.gov.in`) with automatic local JSON fallback.
- **FR-6 (Natural Multilingual TTS):** Synthesize spoken responses in the caller's active language using `edge-tts` (`mr-IN-AarohiNeural`, `hi-IN-SwaraNeural`, `en-IN-NeerjaNeural`) and transcode audio appropriately for Twilio (8kHz μ-law) or Simulator (16kHz/24kHz PCM).
- **FR-7 (Caller Memory Persistence):** Store and retrieve farmer profiles (`phone_number`, `name`, `village`, `district`, `state`, `crops`, `preferred_language`) and call transcripts in SQLite. Extract/update profile facts at the end of each call (or incrementally).
- **FR-8 (Live Judge Dashboard):** Broadcast real-time events (`call_started`, `transcript_turn`, `tool_called`, `profile_updated`, `call_ended`) over `/ws/dashboard` to the React UI.

### Non-Functional Requirements
- **NFR-1 (Zero-Cost Operation):** All services must run on $0 free tiers or local open-source tools without requiring paid subscriptions.
- **NFR-2 (Voice Latency):** Target end-to-end turn latency under **2.5 seconds** (VAD end → STT → LLM → first TTS audio chunk).
- **NFR-3 (Resilience):** External API failures (Agmarknet timeout, Open-Meteo error) must gracefully fall back to cached/local data or polite spoken explanations—never crash an active call.
- **NFR-4 (Simplicity & Conciseness):** Spoken AI responses must be short (2–4 sentences max per turn), conversational, and free of markdown/bullet formatting.

---

## 5. Feature Scope

### MVP (In Scope — Build Now)
- Real PSTN calling via Twilio Free Trial (verified numbers) + Media Streams WebSocket.
- Browser Keypad Phone Simulator in the web UI.
- 2-way voice conversation in Marathi, Hindi, and English with barge-in.
- Agri-RAG knowledge base (seeded with key crops: cotton, soybean, onion, wheat, rice, tomato).
- Live Weather tool (Open-Meteo).
- Live Mandi Prices tool (Agmarknet + local fallback JSON).
- SQLite Caller Memory (remembering farmer by phone number across calls).
- Live Judge/Admin Web Dashboard (live transcript, language badge, tool calls, farmer profile card).

### Post-MVP / Later (Do Not Build in MVP)
- Post-call SMS summary sent to farmer's keypad phone.
- Indian toll-free (`+91 1800`) provisioning via Exotel/Plivo after KYC.
- Outbound proactive alert calls (frost/heavy rain/pest outbreak warnings).
- Human agronomist escalation / warm call transfer.

### Out of Scope
- Native Android/iOS mobile app for farmers.
- User authentication / RBAC for the Judge Dashboard.
- Image/photo-based plant disease upload (since keypad phones cannot send photos).

---

## 6. Technology Stack & Rationale

| Layer | Choice | Rationale ($0 Cost) |
|---|---|---|
| **Backend & WS Server** | Python 3.11+, FastAPI, Uvicorn | Async WebSockets, native Python AI/audio ecosystem. |
| **Telephony (PSTN)** | Twilio Voice (Media Streams) | Free trial credits (no card), clean WebSocket μ-law audio stream, isolated behind `twilio_adapter.py`. |
| **STT** | Groq API (`whisper-large-v3-turbo`) | Free tier, ultra-fast inference, strong Marathi/Hindi/English accuracy + language detection. |
| **LLM Brain** | Google Gemini 2.5 Flash (primary) / Groq `llama-3.3-70b-versatile` (fallback) | Free tiers, fast time-to-first-token, reliable tool calling, strong Marathi/Hindi generation. |
| **TTS** | `edge-tts` | 100% free, no API key, natural Indian voices (`mr-IN-AarohiNeural`, `hi-IN-SwaraNeural`, `en-IN-NeerjaNeural`). |
| **Vector DB (RAG)** | ChromaDB (embedded local) | Zero setup, free, runs in-process with `sentence-transformers` or lightweight embeddings. |
| **Database** | SQLite (`aiosqlite` + SQLAlchemy) | Zero-ops local persistence for farmer profiles, calls, and transcripts. |
| **Weather API** | Open-Meteo | 100% free, no API key required, global/Indian district coverage via geocoding. |
| **Mandi API** | `data.gov.in` Agmarknet + local JSON fallback | Official Indian Mandi data (free API key) + guaranteed offline demo reliability. |
| **Frontend** | React 18, Vite, Tailwind CSS | Fast setup for Live Judge Dashboard + Browser Keypad Simulator. |

---

## 7. Architecture & Data Flows

See [ARCHITECTURE.md](file:///c:/Users/Yash%20Main/Desktop/BitFlare/AI%20Calling%20agent/docs/ARCHITECTURE.md) for detailed diagrams and protocol specs.

### High-Level Flow
1. **Call Initiation:** Twilio hits `POST /api/telephony/incoming` → returns TwiML `<Connect><Stream url="wss://<host>/ws/telephony" /></Connect>`. (Or Browser Simulator connects to `ws://<host>/ws/simulator`).
2. **Audio Ingress & VAD:** Incoming audio chunks (8kHz μ-law from Twilio, 16kHz PCM from Simulator) are normalized to 16kHz PCM16. VAD detects speech start (triggering barge-in if AI is speaking) and speech end (silence threshold ~600ms).
3. **STT:** Buffered utterance audio is sent to Groq Whisper → returns `{ text, language }`.
4. **Agent & Tools:** `agent.py` loads the farmer's SQLite profile + conversation history, calls Gemini 2.5 Flash with the 3 tools (`search_agri_knowledge`, `get_weather_forecast`, `get_mandi_prices`), and streams/generates a concise spoken reply in the detected language.
5. **TTS & Egress:** `tts.py` synthesizes audio via `edge-tts`, converts MP3 → 8kHz μ-law (for Twilio) or PCM16 (for Simulator), and streams chunks back over the WebSocket.
6. **Dashboard Broadcast:** Every state change (`call_started`, `transcript_turn`, `tool_called`, `profile_updated`, `call_ended`) is pushed to connected clients on `/ws/dashboard`.

---

## 8. Selected Project Tree & File Responsibilities

Only modules selected from the Universal Skeleton Catalogue are included. Excluded modules (`mobile/`, `security/`, `infra/`, `observability/`, `automation/`, `hardware/`, `assets/`, `examples/`) are intentionally omitted to keep the hackathon MVP lean.

```text
AI Calling agent/
├── README.md                        # Project overview, quickstart, and architecture summary
├── PROJECT_SPEC.md                  # This master specification
├── .gitignore                       # Ignores .env, __pycache__, node_modules, *.db, chroma_data/
├── .env.example                     # Safe environment variable placeholders (never real secrets)
├── docs/
│   ├── ARCHITECTURE.md              # Detailed system architecture, audio & WS protocols
│   └── SETUP.md                     # Local setup, Twilio Free Trial, ngrok, and seed instructions
├── planning/
│   └── demo_script.md               # 3-minute hackathon pitch & multilingual live call script
├── backend/
│   ├── requirements.txt             # Python dependencies
│   ├── src/
│   │   ├── main.py                  # FastAPI app initialization, CORS, router & WS mounts
│   │   ├── config.py                # Pydantic settings loaded from .env
│   │   ├── api/
│   │   │   ├── routes.py            # /health, /api/telephony/incoming, /api/farmers, /api/calls
│   │   │   └── websockets.py        # /ws/telephony, /ws/simulator, /ws/dashboard
│   │   ├── db/
│   │   │   ├── database.py          # Async SQLite engine & session factory
│   │   │   └── models.py            # ORM models: Farmer, CallSession, TranscriptTurn
│   │   └── services/
│   │       ├── call_manager.py      # Orchestrates active call loop, VAD->STT->Agent->TTS, WS broadcasts
│   │       └── memory_service.py    # Loads farmer context & extracts/saves profile updates post-call
│   ├── ai/
│   │   ├── agent.py                 # Gemini/Groq tool-calling agent loop
│   │   ├── prompts.py               # System prompts for Marathi/Hindi/English spoken persona
│   │   └── rag.py                   # ChromaDB collection loader & semantic search
│   ├── voice/
│   │   ├── audio_utils.py           # Audio conversions: μ-law <-> PCM16, MP3 -> PCM/μ-law, resampling
│   │   ├── vad.py                   # Speech/silence & barge-in detector
│   │   ├── stt.py                   # Groq Whisper STT client
│   │   └── tts.py                   # Edge-TTS synthesizer with voice mapping (mr/hi/en)
│   ├── integrations/
│   │   ├── twilio_adapter.py        # TwiML generator & Twilio Media Streams JSON frame parser/builder
│   │   ├── weather_client.py        # Open-Meteo geocoding + forecast client
│   │   └── mandi_client.py          # Agmarknet API client + mandi_fallback.json loader
│   └── tests/
│       ├── test_tools.py            # Unit tests for weather, mandi fallback, and RAG
│       ├── test_memory.py           # Unit tests for farmer profile creation & recall
│       └── test_pipeline.py         # Integration tests for API routes & audio/agent flow
├── database/
│   └── seeds/
│       ├── agri_knowledge.json      # Curated Indian crop/pest/fertilizer knowledge base
│       └── mandi_fallback.json      # Fallback Mandi prices for key Maharashtra/India crops
├── scripts/
│   └── seed_db.py                   # CLI script to populate ChromaDB & sample SQLite farmers
└── frontend/
    ├── package.json                 # React, Vite, Tailwind, Lucide icons
    ├── vite.config.js               # Vite config with proxy to FastAPI backend
    ├── index.html                   # Entry HTML
    └── src/
        ├── App.jsx                  # Main dashboard layout (Live Feed + Profile + Simulator)
        ├── components/
        │   ├── LiveCallFeed.jsx     # Real-time transcript, language badge & tool-call cards
        │   ├── FarmerProfileCard.jsx# Displays remembered farmer details & past call summaries
        │   └── PhoneSimulator.jsx   # Interactive keypad phone UI + WebSocket mic/speaker streamer
        └── hooks/
            └── useDashboardWS.js    # WebSocket hook for /ws/dashboard state updates
```

---

## 9. Database, API & AI Design

### Database Schema (SQLite)
1. **`farmers`**:
   - `id` (PK), `phone_number` (unique, indexed), `name` (nullable), `village` (nullable), `district` (nullable), `state` (default `"Maharashtra"`), `crops` (JSON list), `preferred_language` (`"mr"` | `"hi"` | `"en"`), `created_at`, `updated_at`.
2. **`call_sessions`**:
   - `id` (PK, UUID), `farmer_id` (FK -> `farmers.id`), `channel` (`"twilio"` | `"simulator"`), `caller_number`, `detected_language`, `summary` (text), `started_at`, `ended_at`.
3. **`transcript_turns`**:
   - `id` (PK), `call_id` (FK -> `call_sessions.id`), `speaker` (`"farmer"` | `"agent"` | `"tool"`), `text` (text), `language` (str), `tool_name` (nullable), `timestamp`.

### REST & WebSocket Endpoints
- `GET /health` → `{ "status": "ok" }`
- `POST /api/telephony/incoming` → Twilio webhook; looks up caller, creates `CallSession`, returns TwiML XML connecting to `wss://<PUBLIC_HOST>/ws/telephony`.
- `GET /api/farmers` & `GET /api/calls` → Returns recent farmers and call history for the dashboard.
- `WS /ws/telephony` → Twilio Media Streams bidirectional audio.
- `WS /ws/simulator` → Browser Phone Simulator bidirectional PCM audio + control JSON (`start_call`, `end_call`).
- `WS /ws/dashboard` → Server-to-client live event stream for the React UI.

### AI & Voice Design
- **Language Mapping:**
  - `mr` → Edge-TTS `mr-IN-AarohiNeural`
  - `hi` → Edge-TTS `hi-IN-SwaraNeural`
  - `en` → Edge-TTS `en-IN-NeerjaNeural`
- **System Prompt Rules:**
  - Act as **KisanVani**, a warm, respectful agricultural expert talking to a farmer on a phone call.
  - Always reply in the **same language** the farmer just spoke (Marathi, Hindi, or English), using simple everyday words—never markdown, bullet points, emojis, or asterisks (since output is spoken aloud).
  - Keep answers concise (2–4 sentences), ask one clarifying question if symptoms are vague, and use tools before guessing weather or market prices.
  - Remind farmers to verify chemical/pesticide dosages with a local Krishi Kendra when recommending sprays.

---

## 10. Environment Variables (`.env.example`)

Never commit real secrets. Provide these keys in `.env.example`:
```ini
# LLM & STT (Free Tiers)
GEMINI_API_KEY=your_google_ai_studio_api_key
GROQ_API_KEY=your_groq_api_key

# Telephony (Twilio Free Trial)
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_PHONE_NUMBER=+1XXXXXXXXXX
PUBLIC_HOST=your-ngrok-domain.ngrok-free.app

# External Data (Optional - falls back to local JSON if unset)
DATA_GOV_API_KEY=your_data_gov_in_api_key

# Storage
DATABASE_URL=sqlite+aiosqlite:///./kisanvani.db
CHROMA_PERSIST_DIR=./chroma_data
```

---

## 11. Security, Error Handling & Testing

- **Security:** Validate Twilio requests (optional toggle in dev mode for local simulator testing), sanitize inputs, never log API keys.
- **Error Handling:**
  - If Gemini rate-limits or errors → automatically fall back to Groq `llama-3.3-70b-versatile`.
  - If Agmarknet fails/times out → serve `mandi_fallback.json` with a note that it is recent reference data.
  - If STT returns empty/noise → politely ask the farmer to repeat in their language.
- **Testing (`backend/tests/`):**
  - `test_tools.py`: Verify Open-Meteo parsing, Mandi fallback behavior, and ChromaDB retrieval.
  - `test_memory.py`: Verify farmer lookup by phone number and profile update after call.
  - `test_pipeline.py`: Verify `/health`, `/api/telephony/incoming` TwiML response, and μ-law/PCM16 round-trip conversion.

---

## 12. Supporting Documents

- [ARCHITECTURE.md](file:///c:/Users/Yash%20Main/Desktop/BitFlare/AI%20Calling%20agent/docs/ARCHITECTURE.md) — Detailed architecture, audio pipeline, and WebSocket message contracts.
- [SETUP.md](file:///c:/Users/Yash%20Main/Desktop/BitFlare/AI%20Calling%20agent/docs/SETUP.md) — Step-by-step installation, seeding, ngrok, and Twilio Free Trial setup.
- [demo_script.md](file:///c:/Users/Yash%20Main/Desktop/BitFlare/AI%20Calling%20agent/planning/demo_script.md) — Hackathon presentation flow and live call test prompts.

---

## 13. Acceptance Criteria & Risks

### Acceptance Criteria
1. `python scripts/seed_db.py` seeds ChromaDB and SQLite cleanly with zero errors.
2. `pytest` passes all unit/integration tests in `backend/tests/`.
3. A user can run a full multi-turn voice conversation in **Marathi, Hindi, and English** via the Browser Phone Simulator AND via a verified Twilio phone call.
4. The Live Judge Dashboard updates transcripts, language badges, tool calls, and farmer profile memory in real time.

### Known Risks & Limitations
- **Twilio Free Trial Restrictions:** Trial accounts only connect to verified phone numbers and play a brief Twilio trial prompt at call start. *Mitigation:* Verify judge/demo numbers in advance and keep the Browser Phone Simulator ready.
- **Turn Latency (~1.5–2.5s):** Modular STT → LLM → TTS is slightly slower than native speech-to-speech. *Mitigation:* Use Groq Whisper + Gemini Flash + sentence-level TTS streaming.
- **Colloquial Dialects:** Rural Marathi/Hindi dialects may occasionally mistranscribe. *Mitigation:* Prompt the LLM to infer phonetic agricultural terms from context and confirm gently.
