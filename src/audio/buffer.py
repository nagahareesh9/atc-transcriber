import collections
import logging
from datetime import datetime, timezone
from typing import Optional

import numpy as np

from src.core.config import VADConfig

logger = logging.getLogger(__name__)

IDLE = "idle"
SPEAKING = "speaking"
TRAILING_SILENCE = "trailing_silence"


class UtteranceBuffer:
    """
    Accumulates audio chunks and uses VAD decisions to segment complete
    utterances (a single radio transmission from start to end of speech).

    State machine:
      IDLE -> SPEAKING (VAD detects speech)
      SPEAKING -> TRAILING_SILENCE (VAD detects silence)
      TRAILING_SILENCE -> SPEAKING (speech resumes within min_silence_duration)
      TRAILING_SILENCE -> IDLE (emit utterance when silence exceeds threshold)
    """

    def __init__(self, config: VADConfig, sample_rate: int = 16000):
        self.config = config
        self.sample_rate = sample_rate
        self.state = IDLE
        self._speech_chunks: list = []
        self._silence_ms: float = 0
        self._speech_ms: float = 0
        # Keep pre-speech audio for natural utterance start
        pre_chunks = max(1, int(config.speech_pad_ms / config.min_speech_duration_ms) + 5)
        self._pre_buffer = collections.deque(maxlen=pre_chunks)

    def feed(self, audio_chunk: np.ndarray, is_speech: bool) -> Optional[dict]:
        """
        Feed an audio chunk and VAD decision.
        Returns a complete utterance dict when ready, else None.
        """
        chunk_ms = len(audio_chunk) / self.sample_rate * 1000

        if self.state == IDLE:
            self._pre_buffer.append(audio_chunk)
            if is_speech:
                self.state = SPEAKING
                self._speech_ms = chunk_ms
                self._speech_chunks = list(self._pre_buffer)
                self._speech_chunks.append(audio_chunk)
                self._pre_buffer.clear()

        elif self.state == SPEAKING:
            self._speech_chunks.append(audio_chunk)
            self._speech_ms += chunk_ms
            if not is_speech:
                self.state = TRAILING_SILENCE
                self._silence_ms = chunk_ms
            # Force-split very long utterances
            if self._speech_ms >= self.config.max_utterance_duration_s * 1000:
                return self._emit()

        elif self.state == TRAILING_SILENCE:
            self._speech_chunks.append(audio_chunk)
            if is_speech:
                self.state = SPEAKING
                self._silence_ms = 0
            else:
                self._silence_ms += chunk_ms
                if self._silence_ms >= self.config.min_silence_duration_ms:
                    if self._speech_ms >= self.config.min_speech_duration_ms:
                        return self._emit()
                    else:
                        self._reset()

        return None

    def _emit(self) -> dict:
        audio = np.concatenate(self._speech_chunks)
        duration_ms = len(audio) / self.sample_rate * 1000
        timestamp = datetime.now(timezone.utc).isoformat()
        self._reset()
        logger.debug(f"Utterance emitted: {duration_ms:.0f}ms")
        return {
            "audio": audio,
            "timestamp": timestamp,
            "duration_ms": duration_ms,
        }

    def _reset(self):
        self.state = IDLE
        self._speech_chunks = []
        self._silence_ms = 0
        self._speech_ms = 0

    def flush(self) -> Optional[dict]:
        """Force emit any buffered speech (e.g. at session end)."""
        if self._speech_chunks and self._speech_ms >= self.config.min_speech_duration_ms:
            return self._emit()
        self._reset()
        return None
