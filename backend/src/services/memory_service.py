import json
from typing import Any
from google import genai
from groq import AsyncGroq
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.db.models import Farmer


def farmer_to_dict(farmer: Farmer) -> dict[str, Any]:
    """Serialize a Farmer ORM model into a JSON-safe dictionary."""
    return {
        "id": farmer.id,
        "phone_number": farmer.phone_number,
        "name": farmer.name,
        "village": farmer.village,
        "district": farmer.district,
        "state": farmer.state,
        "crops": farmer.crops or [],
        "preferred_language": farmer.preferred_language,
    }


async def get_or_create_farmer(db: AsyncSession, phone_number: str) -> Farmer:
    """Fetch an existing farmer by phone number or create a new profile."""
    clean_phone = (phone_number or "anonymous").strip()
    res = await db.execute(select(Farmer).where(Farmer.phone_number == clean_phone))
    farmer = res.scalar_one_or_none()
    if farmer:
        return farmer

    farmer = Farmer(phone_number=clean_phone, crops=[], preferred_language="mr")
    db.add(farmer)
    await db.commit()
    await db.refresh(farmer)
    return farmer


async def extract_and_update_farmer(
    db: AsyncSession,
    farmer: Farmer,
    transcript_turns: list[dict[str, str]],
    last_language: str,
) -> tuple[Farmer, str]:
    """Extract farmer profile details and a short call summary from the transcript."""
    if not transcript_turns:
        return farmer, "No conversation recorded."

    convo_text = "\n".join(f"{t['speaker']}: {t['text']}" for t in transcript_turns)
    prompt = (
        "Extract farmer details and a 1-sentence English summary from this call transcript. "
        "Return ONLY valid JSON with keys: name (string or null), village (string or null), "
        "district (string or null), crops (list of lowercase English crop strings), summary (string).\n\n"
        f"Transcript:\n{convo_text}"
    )

    extracted: dict[str, Any] = {}
    try:
        if settings.GEMINI_API_KEY:
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            resp = await client.aio.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config={"response_mime_type": "application/json", "temperature": 0.1},
            )
            extracted = json.loads(resp.text or "{}")
        elif settings.GROQ_API_KEY:
            client = AsyncGroq(api_key=settings.GROQ_API_KEY)
            resp = await client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.1,
            )
            extracted = json.loads(resp.choices[0].message.content or "{}")
    except Exception:
        extracted = {}

    if extracted.get("name"):
        farmer.name = str(extracted["name"]).strip()
    if extracted.get("village"):
        farmer.village = str(extracted["village"]).strip()
    if extracted.get("district"):
        farmer.district = str(extracted["district"]).strip()

    new_crops = extracted.get("crops") or []
    if isinstance(new_crops, list) and new_crops:
        merged = list(dict.fromkeys([*(farmer.crops or []), *(str(c).lower() for c in new_crops if c)]))
        farmer.crops = merged

    if last_language in ("mr", "hi", "en"):
        farmer.preferred_language = last_language

    await db.commit()
    await db.refresh(farmer)

    summary = str(extracted.get("summary") or f"Completed {len(transcript_turns)}-turn consultation.")
    return farmer, summary
