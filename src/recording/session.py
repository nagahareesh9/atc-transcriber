import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.core.config import RecordingConfig
from src.recording.recorder import AudioRecorder

logger = logging.getLogger(__name__)


class SessionManager:
    """
    Manages flight recording sessions.

    Each session produces:
      recordings/YYYY-MM-DD/session_HHMMSS/audio.wav
      recordings/YYYY-MM-DD/session_HHMMSS/transcript.json
      recordings/YYYY-MM-DD/session_HHMMSS/metadata.json
    """

    def __init__(self, config: RecordingConfig):
        self.config = config
        self.recorder = AudioRecorder(config)
        self.session_dir: Optional[Path] = None
        self._transcripts: list = []
        self._start_time: Optional[float] = None

    def start_session(self):
        if not self.config.enabled:
            logger.info("Recording disabled in config")
            return

        now = datetime.now()
        self.session_dir = (
            Path(self.config.base_dir)
            / now.strftime("%Y-%m-%d")
            / f"session_{now.strftime('%H%M%S')}"
        )
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self._transcripts = []
        self._start_time = time.time()
        self.recorder.open(self.session_dir / "audio.wav")
        logger.info(f"Session started: {self.session_dir}")

    def add_transcript(self, entry: dict):
        """Add a transcript entry with audio offset for sync."""
        if self._start_time is None:
            return
        entry = dict(entry)  # copy
        entry["audio_offset_s"] = round(time.time() - self._start_time, 2)
        self._transcripts.append(entry)
        self._save_transcript()

    def _save_transcript(self):
        if self.session_dir is None:
            return
        path = self.session_dir / "transcript.json"
        with open(path, "w") as f:
            json.dump(self._transcripts, f, indent=2, default=str)

    def end_session(self):
        self.recorder.close()
        if self.session_dir and self._start_time:
            metadata = {
                "start_time": datetime.fromtimestamp(self._start_time).isoformat(),
                "end_time": datetime.now().isoformat(),
                "duration_s": round(time.time() - self._start_time, 1),
                "total_transcripts": len(self._transcripts),
                "audio_file": str(self.session_dir / "audio.wav"),
            }
            with open(self.session_dir / "metadata.json", "w") as f:
                json.dump(metadata, f, indent=2)
            logger.info(
                f"Session ended: {len(self._transcripts)} transcripts, "
                f"{metadata['duration_s']}s"
            )
        self.session_dir = None
        self._start_time = None

    @staticmethod
    def list_sessions(base_dir: str) -> list:
        """List all recorded sessions, newest first."""
        sessions = []
        base = Path(base_dir)
        if not base.exists():
            return sessions
        for meta_file in sorted(base.rglob("metadata.json"), reverse=True):
            try:
                with open(meta_file) as f:
                    meta = json.load(f)
                meta["session_dir"] = str(meta_file.parent)
                sessions.append(meta)
            except (json.JSONDecodeError, IOError):
                continue
        return sessions
