import numpy as np
from fastapi.testclient import TestClient

from src.main import app
from voice.audio_utils import mulaw_to_pcm16_16k, pcm16_16k_to_mulaw
from voice.stt import normalize_language
from voice.vad import EnergyVAD


def test_health_and_incoming_twiml():
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        twiml = client.post("/api/telephony/incoming", data={"From": "+919876543210"})
        assert twiml.status_code == 200
        assert "<Stream url=" in twiml.text
        assert "+919876543210" in twiml.text


def test_mulaw_pcm_roundtrip():
    pcm = (np.sin(np.linspace(0, 20, 320)) * 8000).astype(np.int16).tobytes()
    mulaw = pcm16_16k_to_mulaw(pcm)
    assert len(mulaw) == 160  # 8kHz 8-bit is half sample rate & half width
    restored = mulaw_to_pcm16_16k(mulaw)
    assert abs(len(restored) - len(pcm)) <= 4


def test_normalize_language():
    assert normalize_language("marathi", "नमस्कार") == "mr"
    assert normalize_language("hi", "नमस्ते") == "hi"
    assert normalize_language("english", "hello") == "en"
    assert normalize_language(None, "माझ्या कापसाच्या पानांवर पिवळे डाग आहेत") == "mr"


def test_vad_detects_barge_in_and_utterance():
    vad = EnergyVAD(energy_threshold=500.0, silence_ms_to_end=40, barge_in_ms=20, min_utterance_ms=20)
    loud = np.full(320, 4000, dtype=np.int16).tobytes()  # 20ms @ 16kHz
    quiet = np.zeros(320, dtype=np.int16).tobytes()

    ev1 = vad.process_chunk(loud, agent_speaking=True)
    assert ev1.speech_started is True
    assert ev1.barge_in is True

    vad.process_chunk(quiet, agent_speaking=False)
    ev3 = vad.process_chunk(quiet, agent_speaking=False)
    assert ev3.utterance_pcm is not None
