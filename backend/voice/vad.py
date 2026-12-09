from dataclasses import dataclass, field
import numpy as np


@dataclass
class VADEvent:
    speech_started: bool = False
    barge_in: bool = False
    utterance_pcm: bytes | None = None


@dataclass
class EnergyVAD:
    """Lightweight energy-based Voice Activity Detector for 16kHz PCM16 audio."""

    sample_rate: int = 16000
    energy_threshold: float = 550.0
    silence_ms_to_end: int = 650
    barge_in_ms: int = 180
    min_utterance_ms: int = 250

    _in_speech: bool = False
    _speech_ms: float = 0.0
    _silence_ms: float = 0.0
    _barge_in_fired: bool = False
    _buffer: bytearray = field(default_factory=bytearray)

    def reset(self) -> None:
        self._in_speech = False
        self._speech_ms = 0.0
        self._silence_ms = 0.0
        self._barge_in_fired = False
        self._buffer.clear()

    def process_chunk(self, pcm16_bytes: bytes, agent_speaking: bool = False) -> VADEvent:
        """Process a 16kHz PCM16 chunk and return VAD state transitions."""
        if not pcm16_bytes:
            return VADEvent()

        samples = np.frombuffer(pcm16_bytes, dtype=np.int16)
        if samples.size == 0:
            return VADEvent()

        chunk_ms = (samples.size / self.sample_rate) * 1000.0
        rms = float(np.sqrt(np.mean(samples.astype(np.float32) ** 2)))
        is_voice = rms >= self.energy_threshold

        event = VADEvent()

        if is_voice:
            if not self._in_speech:
                self._in_speech = True
                self._speech_ms = 0.0
                self._silence_ms = 0.0
                self._barge_in_fired = False
                self._buffer.clear()
                event.speech_started = True

            self._speech_ms += chunk_ms
            self._silence_ms = 0.0
            self._buffer.extend(pcm16_bytes)

            if agent_speaking and not self._barge_in_fired and self._speech_ms >= self.barge_in_ms:
                self._barge_in_fired = True
                event.barge_in = True

        elif self._in_speech:
            self._silence_ms += chunk_ms
            self._buffer.extend(pcm16_bytes)

            if self._silence_ms >= self.silence_ms_to_end:
                utterance = bytes(self._buffer) if self._speech_ms >= self.min_utterance_ms else None
                self.reset()
                event.utterance_pcm = utterance

        return event
