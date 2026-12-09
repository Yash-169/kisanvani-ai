import json
from pathlib import Path
from typing import Any
import httpx

from src.config import settings

AGMARKNET_RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
AGMARKNET_URL = f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE_ID}"


def _load_fallback_data() -> list[dict[str, Any]]:
    path = Path(settings.MANDI_FALLBACK_PATH)
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


async def get_mandi_prices(crop: str, location: str = "Maharashtra") -> dict[str, Any]:
    """Fetch Mandi crop prices from Agmarknet (data.gov.in) with local JSON fallback."""
    crop_q = (crop or "").strip().lower()
    loc_q = (location or "").strip().lower()

    if settings.DATA_GOV_API_KEY:
        try:
            params = {
                "api-key": settings.DATA_GOV_API_KEY,
                "format": "json",
                "limit": 5,
                "filters[commodity]": crop.strip().title(),
            }
            if loc_q and loc_q != "india":
                params["filters[state]"] = location.strip().title()

            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(AGMARKNET_URL, params=params)
                resp.raise_for_status()
                records = resp.json().get("records") or []
                if records:
                    formatted = [
                        {
                            "crop": r.get("commodity", crop),
                            "market": f"{r.get('market', '')} ({r.get('district', '')})".strip(),
                            "state": r.get("state", ""),
                            "min_price": r.get("min_price"),
                            "max_price": r.get("max_price"),
                            "modal_price": r.get("modal_price"),
                            "unit": "INR per Quintal",
                            "arrival_date": r.get("arrival_date", ""),
                            "source": "Agmarknet Live",
                        }
                        for r in records[:3]
                    ]
                    return {"results": formatted, "source": "Agmarknet Live"}
        except Exception:
            pass

    fallback = _load_fallback_data()
    matches = [
        row
        for row in fallback
        if (not crop_q or crop_q in row["crop"].lower())
        and (not loc_q or loc_q in row["market"].lower() or loc_q in row["state"].lower())
    ]
    if not matches and crop_q:
        matches = [row for row in fallback if crop_q in row["crop"].lower()]
    if not matches:
        matches = fallback[:3]

    return {
        "results": matches[:3],
        "source": "Fallback Reference Data",
        "note": "Showing recent reference Mandi rates.",
    }
