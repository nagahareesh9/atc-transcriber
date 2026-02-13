import logging
from typing import Callable, Optional

import numpy as np
import sounddevice as sd

from src.core.config import AudioConfig

logger = logging.getLogger(__name__)


class AudioCapture:
    """Captures mono audio from USB audio interface at 16kHz using sounddevice."""

    def __init__(self, config: AudioConfig):
        self.config = config
        self.stream: Optional[sd.InputStream] = None
        self._callback: Optional[Callable] = None
        self._device_index = self._find_device()

    def _find_device(self) -> Optional[int]:
        """Auto-detect USB audio device by name pattern."""
        if self.config.device_index is not None:
            return self.config.device_index

        pattern = self.config.device_name_pattern.lower()
        devices = sd.query_devices()
        for i, dev in enumerate(devices):
            if pattern in dev["name"].lower() and dev["max_input_channels"] > 0:
                logger.info(f"Auto-detected audio device: [{i}] {dev['name']}")
                return i

        logger.warning(f"No device matching '{self.config.device_name_pattern}' found, using default")
        return None

    def start(self, callback: Callable):
        """Start capturing audio. Callback receives float32 numpy arrays."""
        self._callback = callback
        chunk_samples = int(self.config.sample_rate * self.config.chunk_duration_ms / 1000)

        self.stream = sd.InputStream(
            device=self._device_index,
            samplerate=self.config.sample_rate,
            channels=self.config.channels,
            dtype="float32",
            blocksize=chunk_samples,
            callback=self._stream_callback,
        )
        self.stream.start()
        logger.info(
            f"Audio capture started: device={self._device_index}, "
            f"rate={self.config.sample_rate}, chunk={chunk_samples} samples"
        )

    def _stream_callback(self, indata, frames, time_info, status):
        if status:
            logger.warning(f"Audio status: {status}")
        audio_chunk = indata[:, 0].copy()
        if self._callback:
            self._callback(audio_chunk)

    def stop(self):
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
            logger.info("Audio capture stopped")

    @staticmethod
    def list_devices() -> list:
        """List all audio input devices for setup/debugging."""
        return [
            {
                "index": i,
                "name": d["name"],
                "inputs": d["max_input_channels"],
                "rate": d["default_samplerate"],
            }
            for i, d in enumerate(sd.query_devices())
            if d["max_input_channels"] > 0
        ]
