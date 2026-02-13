import logging
import threading
import time

import numpy as np

from src.audio.buffer import UtteranceBuffer
from src.audio.capture import AudioCapture
from src.audio.enhancer import AudioEnhancer
from src.audio.vad import VoiceActivityDetector
from src.core.config import AppConfig
from src.core.events import EventBus
from src.nlp.postprocessor import ATCPostProcessor
from src.recording.session import SessionManager
from src.transcription.engine import TranscriptionEngine

logger = logging.getLogger(__name__)


class TranscriptionPipeline:
    """
    Main pipeline orchestrator. Wires together:
    audio capture -> VAD -> utterance buffer -> enhancer ->
    whisper inference -> NLP post-processing -> events
    """

    def __init__(self, config: AppConfig):
        self.config = config
        self.event_bus = EventBus()
        self.start_time = time.time()

        # Audio subsystem
        self.audio_capture = AudioCapture(config.audio)
        self.vad = VoiceActivityDetector(config.vad)
        self.utterance_buffer = UtteranceBuffer(config.vad, config.audio.sample_rate)
        self.enhancer = AudioEnhancer(config.enhancer)

        # Transcription
        self.engine = TranscriptionEngine(config.transcription)

        # NLP
        self.postprocessor = ATCPostProcessor()

        # Recording
        self.session_manager = SessionManager(config.recording)

        # Transcription runs in a worker thread to avoid blocking audio
        self._transcription_queue = []
        self._transcription_lock = threading.Lock()
        self._transcription_thread: threading.Thread = None
        self._running = False

    def start(self):
        """Start the full pipeline."""
        logger.info("Starting transcription pipeline...")
        self.engine.load_model()
        self.session_manager.start_session()

        self._running = True
        self._transcription_thread = threading.Thread(
            target=self._transcription_worker, daemon=True
        )
        self._transcription_thread.start()

        self.audio_capture.start(callback=self._on_audio_chunk)
        logger.info("Pipeline running. Listening for audio...")

    def _on_audio_chunk(self, audio_chunk: np.ndarray):
        """Called for every audio chunk (~30ms) from the capture stream."""
        # Always feed raw audio to recorder
        self.session_manager.recorder.write(audio_chunk)

        # Run VAD
        is_speech = self.vad.process_chunk(audio_chunk)

        # Feed to utterance buffer
        utterance = self.utterance_buffer.feed(audio_chunk, is_speech)
        if utterance is not None:
            # Queue for transcription (non-blocking)
            with self._transcription_lock:
                self._transcription_queue.append(utterance)

    def _transcription_worker(self):
        """Background thread that processes utterances through Whisper + NLP."""
        while self._running:
            utterance = None
            with self._transcription_lock:
                if self._transcription_queue:
                    utterance = self._transcription_queue.pop(0)

            if utterance is None:
                time.sleep(0.05)
                continue

            try:
                self._process_utterance(utterance)
            except Exception:
                logger.exception("Error processing utterance")

    def _process_utterance(self, utterance: dict):
        """Run a complete utterance through transcription + NLP."""
        audio = utterance["audio"]

        # Enhance audio
        if self.config.enhancer.enabled:
            audio = self.enhancer.enhance(audio)

        # Transcribe
        result = self.engine.transcribe(audio)

        # Skip empty/noise results
        if not result.text.strip():
            return

        # Post-process
        processed = self.postprocessor.process(result)
        processed["timestamp"] = utterance["timestamp"]
        processed["audio_duration_s"] = round(utterance["duration_ms"] / 1000, 2)
        processed["latency_ms"] = int(result.inference_time_s * 1000)

        # Log
        logger.info(
            f"[{processed['speaker']:7s}] [{processed['confidence']:.0%}] "
            f"({processed['latency_ms']}ms) {processed['display_text']}"
        )

        # Save to session
        self.session_manager.add_transcript(processed)

        # Emit to web UI
        self.event_bus.emit("transcript_ready", processed)

    def stop(self):
        """Gracefully stop the pipeline."""
        logger.info("Stopping pipeline...")
        self._running = False
        self.audio_capture.stop()

        # Flush any remaining utterance
        remaining = self.utterance_buffer.flush()
        if remaining:
            self._process_utterance(remaining)

        if self._transcription_thread:
            self._transcription_thread.join(timeout=10)

        self.session_manager.end_session()
        logger.info("Pipeline stopped.")
