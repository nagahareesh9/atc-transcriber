import logging
import queue
import threading
import wave
from pathlib import Path
from typing import Optional

import numpy as np

from src.core.config import RecordingConfig

logger = logging.getLogger(__name__)


class AudioRecorder:
    """
    Records raw audio to WAV files with a non-blocking background writer.
    16-bit PCM at 16kHz mono (~115 MB/hour).
    """

    def __init__(self, config: RecordingConfig):
        self.config = config
        self._wav: Optional[wave.Wave_write] = None
        self._queue: queue.Queue = queue.Queue(maxsize=2000)
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._filepath: Optional[Path] = None

    def open(self, filepath: Path):
        filepath.parent.mkdir(parents=True, exist_ok=True)
        self._filepath = filepath
        self._wav = wave.open(str(filepath), "wb")
        self._wav.setnchannels(1)
        self._wav.setsampwidth(2)  # 16-bit
        self._wav.setframerate(16000)
        self._running = True
        self._thread = threading.Thread(target=self._writer_loop, daemon=True)
        self._thread.start()
        logger.info(f"Recording to {filepath}")

    def write(self, audio_chunk: np.ndarray):
        """Queue audio chunk for writing. Non-blocking, drops if full."""
        if not self._running or not self._wav:
            return
        pcm = (audio_chunk * 32767).clip(-32768, 32767).astype(np.int16).tobytes()
        try:
            self._queue.put_nowait(pcm)
        except queue.Full:
            pass  # Drop rather than block the audio thread

    def _writer_loop(self):
        while self._running or not self._queue.empty():
            try:
                data = self._queue.get(timeout=0.5)
                self._wav.writeframes(data)
            except queue.Empty:
                continue
            except Exception:
                logger.exception("Error writing audio")

    def close(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None
        if self._wav:
            self._wav.close()
            self._wav = None
            logger.info(f"Recording saved: {self._filepath}")

    @property
    def is_recording(self) -> bool:
        return self._running
