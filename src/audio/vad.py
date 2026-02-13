import logging
import os

import numpy as np

from src.core.config import VADConfig

logger = logging.getLogger(__name__)


class VoiceActivityDetector:
    """
    Energy-based Voice Activity Detection optimized for ATC radio.

    Uses RMS energy with adaptive threshold — simple, fast, no external
    dependencies. ATC radio has clear speech/silence boundaries due to
    push-to-talk, so energy-based VAD works well here.
    """

    def __init__(self, config: VADConfig):
        self.config = config
        self._noise_floor = 0.01  # Will adapt over time
        self._alpha = 0.02  # Smoothing factor for noise floor adaptation
        logger.info("Energy-based VAD initialized (threshold=%.2f)", config.threshold)

    def process_chunk(self, audio_chunk: np.ndarray) -> bool:
        """
        Process a single audio chunk (~30ms at 16kHz = 480 samples).
        Returns True if speech is detected.
        """
        rms = np.sqrt(np.mean(audio_chunk ** 2))

        # Adaptive noise floor (only update during quiet periods)
        if rms < self._noise_floor * 2:
            self._noise_floor = (1 - self._alpha) * self._noise_floor + self._alpha * rms

        # Speech if RMS is significantly above noise floor
        # The threshold config value scales the sensitivity
        dynamic_threshold = max(self._noise_floor * (3 + self.config.threshold * 10), 0.005)
        return rms > dynamic_threshold

    def reset(self):
        """Reset internal state between sessions."""
        self._noise_floor = 0.01
