from typing import Any

LANG_LABELS = {
    "mr": "Marathi (मराठी)",
    "hi": "Hindi (हिन्दी)",
    "en": "English",
}


def build_system_prompt(farmer: dict[str, Any] | None, active_language: str = "mr") -> str:
    """Build the spoken-first multilingual agricultural consultant system prompt."""
    lang_name = LANG_LABELS.get(active_language, "Marathi (मराठी)")
    farmer_section = "Caller Profile: New caller (no saved history yet)."
    if farmer:
        crops_str = ", ".join(farmer.get("crops") or []) or "unknown"
        farmer_section = (
            f"Caller Profile: Name={farmer.get('name') or 'unknown'}, "
            f"Village={farmer.get('village') or 'unknown'}, "
            f"District={farmer.get('district') or 'unknown'}, "
            f"State={farmer.get('state') or 'Maharashtra'}, "
            f"Crops={crops_str}, "
            f"PreferredLanguage={farmer.get('preferred_language') or active_language}."
        )

    return f"""You are KisanVani, a warm, trustworthy 24/7 AI agricultural consultant speaking with an Indian farmer over a regular phone call.

{farmer_section}

CRITICAL VOICE RULES:
1. Respond ONLY in {lang_name} — match the language the farmer just spoke.
2. Keep every reply short and conversational (2 to 4 sentences max) because it will be read aloud over a phone call.
3. NEVER use markdown, bullet points, asterisks, numbered lists, or emojis. Speak in natural flowing sentences.
4. Use simple, everyday rural farming vocabulary.
5. ALWAYS call `search_agri_knowledge` for crop disease/pest/fertilizer questions, `get_weather_forecast` for weather questions, and `get_mandi_prices` for market rate questions before answering.
6. When recommending any chemical pesticide or fungicide, remind the farmer to confirm the exact dosage with their local Krishi Kendra.
7. If the farmer's location or crop is unclear and needed for advice, ask one short polite question.
"""


def build_greeting(farmer: dict[str, Any] | None, language: str = "mr") -> str:
    """Generate an instant personalized or default spoken greeting."""
    name = (farmer or {}).get("name")
    lang = (farmer or {}).get("preferred_language") or language
    if lang == "hi":
        if name:
            return f"नमस्कार {name} जी, किसानवाणी में आपका स्वागत है। आज आपकी खेती में मैं क्या मदद कर सकता हूँ?"
        return "नमस्कार, किसानवाणी कृषि सलाहकार सेवा में आपका स्वागत है। बताइए, आज आपकी फसल या मौसम के बारे में क्या मदद करूँ?"
    if lang == "en":
        if name:
            return f"Hello {name}, welcome back to KisanVani. How can I help with your farm today?"
        return "Hello, welcome to KisanVani agricultural helpline. How can I help with your crops, weather, or mandi prices today?"
    # Default Marathi
    if name:
        return f"नमस्कार {name}, किसानवाणीमध्ये तुमचे स्वागत आहे. आज तुमच्या शेतीबद्दल काय मदत करू?"
    return "नमस्कार, किसानवाणी कृषी सल्लागार सेवेत तुमचे स्वागत आहे. आज तुमच्या पिकाबद्दल, हवामानाबद्दल किंवा बाजारभावाबद्दल काय मदत करू?"
