import gc
import logging
import time
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np

from src.core.config import TranscriptionConfig
from src.transcription.prompt import AviationPromptBuilder

logger = logging.getLogger(__name__)


@dataclass
class TranscriptionResult:
    text: str
    segments: List[dict] = field(default_factory=list)
    language: str = "en"
    language_probability: float = 1.0
    duration_s: float = 0.0
    inference_time_s: float = 0.0


class TranscriptionEngine:
    """
    GPU-accelerated Whisper inference via faster-whisper (CTranslate2 backend).

    Supports:
    - Pre-converted CTranslate2 models from HuggingFace (fastest)
    - Standard HuggingFace Whisper models (auto-converted on first load)
    - Local directory paths
    """

    def __init__(self, config: TranscriptionConfig):
        self.config = config
        self.model = None
        self.prompt_builder = AviationPromptBuilder(config.custom_prompt)

    def load_model(self):
        """Load the Whisper model onto GPU (or CPU fallback)."""
        from faster_whisper import WhisperModel

        logger.info(
            f"Loading model '{self.config.model_name}' "
            f"on {self.config.device} ({self.config.compute_type})..."
        )
        try:
            self.model = WhisperModel(
                self.config.model_name,
                device=self.config.device,
                compute_type=self.config.compute_type,
            )
            logger.info("Model loaded on GPU")
        except Exception as e:
            logger.warning(f"GPU load failed ({e}), falling back to CPU")
            self.model = WhisperModel(
                self.config.model_name,
                device="cpu",
                compute_type="int8",
            )
            logger.info("Model loaded on CPU")

    def transcribe(self, audio: np.ndarray) -> TranscriptionResult:
        """Transcribe a complete utterance (1D float32 array at 16kHz)."""
        if self.model is None:
            self.load_model()

        prompt = self.prompt_builder.build(self.config.initial_prompt_mode)

        start = time.time()
        segments_iter, info = self.model.transcribe(
            audio,
            beam_size=self.config.beam_size,
            language=self.config.language,
            vad_filter=False,
            initial_prompt=prompt if prompt else None,
            word_timestamps=False,
            condition_on_previous_text=False,
        )

        segments = []
        text_parts = []
        for seg in segments_iter:
            segments.append({
                "start": seg.start,
                "end": seg.end,
                "text": seg.text.strip(),
                "avg_logprob": seg.avg_logprob,
                "no_speech_prob": seg.no_speech_prob,
            })
            text_parts.append(seg.text.strip())

        inference_time = time.time() - start

        return TranscriptionResult(
            text=" ".join(text_parts),
            segments=segments,
            language=info.language,
            language_probability=info.language_probability,
            duration_s=len(audio) / 16000,
            inference_time_s=inference_time,
        )

    def switch_model(self, model_name: str, compute_type: Optional[str] = None):
        """Hot-swap to a different model without restarting the app."""
        logger.info(f"Switching model to '{model_name}'")
        self.config.model_name = model_name
        if compute_type:
            self.config.compute_type = compute_type
        del self.model
        self.model = None
        gc.collect()
        try:
            import torch
            torch.cuda.empty_cache()
        except ImportError:
            pass
        self.load_model()
