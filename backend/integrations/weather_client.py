from typing import Any
import httpx

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


async def get_weather_forecast(location: str) -> dict[str, Any]:
    """Fetch live 3-day agricultural weather forecast for an Indian location via Open-Meteo."""
    clean_location = (location or "Nashik").strip()
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            geo_resp = await client.get(
                GEOCODE_URL,
                params={"name": clean_location, "count": 1, "language": "en", "format": "json"},
            )
            geo_resp.raise_for_status()
            results = geo_resp.json().get("results") or []
            if not results:
                return {
                    "location": clean_location,
                    "error": f"Could not find coordinates for {clean_location}.",
                }

            place = results[0]
            lat, lon = place["latitude"], place["longitude"]
            resolved_name = f"{place.get('name', clean_location)}, {place.get('admin1', '')}".strip(", ")

            wx_resp = await client.get(
                FORECAST_URL,
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
                    "timezone": "Asia/Kolkata",
                    "forecast_days": 3,
                },
            )
            wx_resp.raise_for_status()
            wx = wx_resp.json()

            current = wx.get("current", {})
            daily = wx.get("daily", {})
            days = []
            dates = daily.get("time", [])
            for idx, day_str in enumerate(dates):
                days.append(
                    {
                        "date": day_str,
                        "temp_max_c": daily.get("temperature_2m_max", [None])[idx],
                        "temp_min_c": daily.get("temperature_2m_min", [None])[idx],
                        "rain_mm": daily.get("precipitation_sum", [0])[idx],
                        "rain_probability_pct": daily.get("precipitation_probability_max", [0])[idx],
                    }
                )

            return {
                "location": resolved_name,
                "current_temp_c": current.get("temperature_2m"),
                "humidity_pct": current.get("relative_humidity_2m"),
                "wind_kmh": current.get("wind_speed_10m"),
                "forecast_3_days": days,
                "source": "Open-Meteo Live",
            }
    except Exception as exc:
        return {
            "location": clean_location,
            "error": f"Weather service temporarily unavailable: {exc}",
        }
