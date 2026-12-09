import pytest

from ai.rag import AgriKnowledgeBase
from integrations.mandi_client import get_mandi_prices
from integrations.weather_client import get_weather_forecast


@pytest.mark.asyncio
async def test_mandi_fallback_returns_onion():
    res = await get_mandi_prices(crop="onion", location="Nashik")
    assert "results" in res
    assert len(res["results"]) >= 1
    assert any("onion" in r["crop"].lower() for r in res["results"])


def test_rag_keyword_fallback_returns_cotton_advice():
    kb = AgriKnowledgeBase()
    results = kb._keyword_fallback(query="yellow spots wilting", crop="cotton", top_k=2)
    assert len(results) >= 1
    assert any(r["crop"] == "cotton" for r in results)


@pytest.mark.asyncio
async def test_weather_client_handles_empty_gracefully(monkeypatch):
    async def mock_fail(*args, **kwargs):
        raise RuntimeError("network disabled")

    import httpx

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_fail)
    res = await get_weather_forecast("Nashik")
    assert res["location"] == "Nashik"
    assert "error" in res
