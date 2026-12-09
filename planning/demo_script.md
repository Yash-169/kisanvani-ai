# Hackathon Demo Script — KisanVani AI (3 Minutes)

Use this script to demonstrate **KisanVani AI** clearly to judges—highlighting zero-barrier keypad phone access, Marathi/Hindi/English fluency, live tool calling, and caller memory.

---

## Pre-Demo Checklist
- [ ] Backend running on `:8000` (`seed_db.py` already executed).
- [ ] Frontend Live Judge Dashboard open on `:5179` (visible on projector/screen share).
- [ ] If using Twilio PSTN: `ngrok` running, `PUBLIC_HOST` updated, and demo phone number verified in Twilio Console.
- [ ] Backup ready: Browser Keypad Phone Simulator tab open in case of poor venue cell reception.

---

## Minute 0:00 – 0:45 | The Problem & Hook
- **Pitch:** *"Over 100 million farmers in India still use basic keypad phones or face literacy and internet barriers. Existing AgriTech apps can't reach them. With KisanVani AI, a farmer just dials one toll-free number—no smartphone, no internet, no reading required."*
- **Action:** Point to the **Live Judge Dashboard** on screen. Dial the Twilio number from a basic/verified phone (speakerphone on) **OR** press **Call** on the Browser Keypad Simulator.

---

## Minute 0:45 – 2:15 | Live Multilingual Call Demo

### Turn 1 — Marathi (Crop Diagnosis + Agri-RAG)
- **Caller says:** *"नमस्कार, माझ्या कापसाच्या पानांवर पिवळे डाग पडले आहेत आणि पाने कोमेजत आहेत. काय करू?"*
  *(Hello, my cotton leaves have yellow spots and are wilting. What should I do?)*
- **What Judges See on Dashboard:**
  - Language badge switches to **`MR (Marathi)`**.
  - Tool card lights up: `search_agri_knowledge(crop="cotton", query="yellow spots wilting")`.
  - Agent replies in natural spoken Marathi with actionable advice.

### Turn 2 — Hindi (Live Weather + Barge-In)
- **Caller interrupts / asks in Hindi:** *"अच्छा, मैं नासिक से बोल रहा हूँ, मेरा नाम रमेश है। आज और कल बारिश का मौसम कैसा रहेगा?"*
  *(Okay, I'm calling from Nashik, my name is Ramesh. How is the rain forecast for today and tomorrow?)*
- **What Judges See on Dashboard:**
  - Language badge switches seamlessly to **`HI (Hindi)`**.
  - Tool card lights up: `get_weather_forecast(location="Nashik")`.
  - Agent gives real-time Open-Meteo weather advice in Hindi.

### Turn 3 — English / Hinglish (Live Mandi Price)
- **Caller asks:** *"And what is today's onion rate in Nashik mandi?"*
- **What Judges See on Dashboard:**
  - Language badge switches to **`EN (English)`**.
  - Tool card lights up: `get_mandi_prices(crop="Onion", location="Nashik")`.
  - Agent reads out current modal/min/max prices.

---

## Minute 2:15 – 3:00 | Caller Memory & Closing
- **Action:** End the call.
- **What Judges See on Dashboard:**
  - **Farmer Profile Card** updates automatically: `Name: Ramesh | District: Nashik | Crops: Cotton, Onion | Preferred Language: MR/HI`.
- **Optional 10-sec Encore:** Dial again from the same number—the agent greets *"नमस्कार रमेश जी..."* by name, proving persistent memory across calls!
- **Closing:** *"One phone call, three languages, live weather and Mandi data, and zero app barriers—built 100% on free-tier/open-source infrastructure."*
