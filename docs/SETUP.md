# Setup & Run Guide — KisanVani AI

Follow these steps to run **KisanVani AI** locally at **$0 cost** using free-tier APIs, the Browser Phone Simulator, and (optionally) a real Twilio Free Trial phone number.

---

## 1. Prerequisites

- **Python 3.11+**
- **Node.js 18+** & `npm`
- **FFmpeg** installed and on `PATH` (required by `pydub`/`audio_utils` for MP3 → PCM/μ-law conversion)
- Free accounts & API keys:
  1. **Google AI Studio** (`GEMINI_API_KEY`) — free tier
  2. **Groq Console** (`GROQ_API_KEY`) — free tier (used for Whisper STT + LLM fallback)
  3. **Twilio Free Trial** *(optional for real phone calls)* (`TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`)
  4. **ngrok** *(optional, only needed to expose local backend to Twilio)*

---

## 2. Environment Configuration

1. Copy `.env.example` to `.env` in the project root:
   ```bash
   cp .env.example .env
   ```
2. Fill in your `GEMINI_API_KEY` and `GROQ_API_KEY` (and Twilio keys if testing real PSTN calls). Never commit `.env` to Git.

---

## 3. Backend Setup & Database Seeding

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Seed the Agri Knowledge Base (ChromaDB) and SQLite database:
```bash
python ../scripts/seed_db.py
```

Start the FastAPI backend:
```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Verify health: open `http://localhost:8000/health`.

---

## 4. Frontend Setup (Live Judge Dashboard + Phone Simulator)

```bash
cd frontend
npm install
npm run dev
```

Open the dashboard at `http://localhost:5179`.

---

## 5. Connecting a Real Phone Call (Twilio Free Trial)

1. Start `ngrok` in a separate terminal:
   ```bash
   ngrok http 8000
   ```
2. Copy the `https://xxxx.ngrok-free.app` hostname (without `https://`) into `PUBLIC_HOST` in `.env`, and restart the backend.
3. In the **Twilio Console**:
   - Go to **Phone Numbers → Manage → Active numbers** and select your trial number.
   - Under **Voice Configuration → A call comes in**, set Webhook URL to:
     `https://xxxx.ngrok-free.app/api/telephony/incoming` (`HTTP POST`).
   - Under **Verified Caller IDs**, add the phone numbers you will use during the demo.
4. Dial your Twilio number from a verified phone and watch the Live Judge Dashboard!

---

## 6. Running Tests

```bash
cd backend
pytest tests/
```
