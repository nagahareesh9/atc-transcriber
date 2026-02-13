import logging

import numpy as np
import torch

from src.core.config import VADConfig

logger = logging.getLogger(__name__)


class VoiceActivityDetector:
    """
    Wraps Silero VAD for speech detection on 30ms audio chunks.
    Runs on CPU to avoid competing with Whisper for the GPU.
    """

    def __init__(self, config: VADConfig):
        self.config = config
        self._model = None
        self._load_model()

    def _load_model(self):
        model, _ = torch.hub.load(
            repo_or_dir="snakers4/silero-vad",
            model="silero_vad",
            trust_repo=True,
        )
        model.eval()
        self._model = model
        logger.info("Silero VAD model loaded")

    def process_chunk(self, audio_chunk: np.ndarray) -> bool:
        """
        Process a single audio chunk (typically 30ms at 16kHz = 480 samples).
        Returns True if speech is detected above threshold.
        """
        tensor = torch.from_numpy(audio_chunk).float()
        with torch.no_grad():
            probability = self._model(tensor, 16000).item()
        return probability >= self.config.threshold

    def reset(self):
        """Reset internal state between sessions."""
        self._model.reset_states()
