# KisanVani AI — Voice-First AI Agricultural Calling Agent

**KisanVani AI** is a 24/7 voice-first AI agricultural consultant accessible over a regular phone call—built for farmers using basic keypad phones with zero smartphone, internet, or literacy barriers.

Supports **Marathi (`mr-IN`)**, **Hindi (`hi-IN`)**, and **English (`en-IN`)** with automatic language detection, live weather & Mandi prices, agricultural RAG knowledge, persistent caller memory, and a **Live Judge Dashboard + Browser Keypad Phone Simulator**.

---

## Key Features
- **Real PSTN Phone Calls (Twilio Media Streams)** + **Browser Keypad Phone Simulator**
- **Multilingual 2-Way Voice** in Marathi, Hindi, and English (`Groq Whisper` STT + `Edge-TTS`)
- **Barge-In / Interruption Handling** via real-time Voice Activity Detection
- **AI Agent with Live Tools** (`Gemini 2.5 Flash` + `Groq` fallback):
  - `search_agri_knowledge` (ChromaDB RAG over Indian crop/pest/soil advisories)
  - `get_weather_forecast` (Open-Meteo live geocoding + 3-day forecast)
  - `get_mandi_prices` (Agmarknet `data.gov.in` + local fallback dataset)
- **Caller Memory** (SQLite remembers farmer name, location, crops, and language across calls)
- **Live Judge Dashboard** (React + Vite + Tailwind WebSocket feed)

---

## Quickstart

See [docs/SETUP.md](docs/SETUP.md) for full instructions, [PROJECT_SPEC.md](PROJECT_SPEC.md) for the complete specification, and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for system design.

```bash
# 1. Configure environment
cp .env.example .env

# 2. Backend setup & seed
cd backend
python -m venv .venv
.venv\Scripts\activate      # Windows
pip install -r requirements.txt
python ../scripts/seed_db.py
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# 3. Frontend setup (in a new terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:5179` for the Live Judge Dashboard & Browser Keypad Phone Simulator.
