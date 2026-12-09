import audioop
import io
import wave
import av


def mulaw_to_pcm16_16k(mulaw_bytes: bytes) -> bytes:
    """Convert 8kHz 8-bit mu-law audio to 16kHz 16-bit signed PCM."""
    if not mulaw_bytes:
        return b""
    pcm_8k = audioop.ulaw2lin(mulaw_bytes, 2)
    pcm_16k, _ = audioop.ratecv(pcm_8k, 2, 1, 8000, 16000, None)
    return pcm_16k


def pcm16_16k_to_mulaw(pcm16_bytes: bytes) -> bytes:
    """Convert 16kHz 16-bit signed PCM to 8kHz 8-bit mu-law."""
    if not pcm16_bytes:
        return b""
    pcm_8k, _ = audioop.ratecv(pcm16_bytes, 2, 1, 16000, 8000, None)
    return audioop.lin2ulaw(pcm_8k, 2)


def pcm16_to_wav_bytes(pcm16_bytes: bytes, sample_rate: int = 16000) -> bytes:
    """Wrap raw mono PCM16 bytes in a WAV container for STT API upload."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm16_bytes)
    return buf.getvalue()


def mp3_bytes_to_pcm16(mp3_bytes: bytes, target_rate: int = 16000) -> bytes:
    """Decode in-memory MP3 bytes to mono 16-bit signed PCM using PyAV."""
    if not mp3_bytes:
        return b""
    container = av.open(io.BytesIO(mp3_bytes), format="mp3")
    resampler = av.AudioResampler(format="s16", layout="mono", rate=target_rate)
    chunks: list[bytes] = []
    for frame in container.decode(audio=0):
        for resampled in resampler.resample(frame):
            chunks.append(resampled.to_ndarray().tobytes())
    for resampled in resampler.resample(None):
        chunks.append(resampled.to_ndarray().tobytes())
    container.close()
    return b"".join(chunks)
