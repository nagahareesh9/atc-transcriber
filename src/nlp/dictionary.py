import json
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

# Known Whisper misrecognitions for aviation terms
DEFAULT_CORRECTIONS = {
    # Phonetic alphabet misrecognitions
    "alfa": "Alpha",
    "arthur": "Alpha",
    "al far": "Alpha",
    "brother": "Bravo",
    "bravo.": "Bravo",
    "sarah": "Sierra",
    "sierra.": "Sierra",
    "tangle": "Tango",
    "tang go": "Tango",
    "fox trot": "Foxtrot",
    "fox-trot": "Foxtrot",
    "jewel yet": "Juliet",
    "julliette": "Juliet",
    "key low": "Kilo",
    "leema": "Lima",
    "my key": "Mike",
    "no vember": "November",
    "pair pa": "Papa",
    "kwuh beck": "Quebec",
    "you knee form": "Uniform",
    "whisky": "Whiskey",
    "x ray": "Xray",
    "x-ray": "Xray",
    "yang key": "Yankee",
    "zoo loo": "Zulu",
    # Number misrecognitions
    "niner": "niner",  # already correct
    "tree": "three",
    "fower": "four",
    "fife": "five",
    # Common ATC misrecognitions
    "will co": "wilco",
    "rodger": "roger",
    "may day": "mayday",
    "pan pan": "pan-pan",
    "squak": "squawk",
    "altimiter": "altimeter",
    "disend": "descend",
    "asend": "ascend",
    "runnway": "runway",
    "clearred": "cleared",
    "a tis": "ATIS",
    "atus": "ATIS",
}

# Repetition patterns that indicate Whisper hallucination
REPETITION_PATTERN = re.compile(r"(\b\w+\b)(?:\s+\1){4,}", re.IGNORECASE)


class AviationDictionary:
    """Corrects known Whisper misrecognitions of aviation terminology."""

    def __init__(self, corrections_file: str = None):
        self.corrections = dict(DEFAULT_CORRECTIONS)
        if corrections_file and Path(corrections_file).exists():
            with open(corrections_file) as f:
                extra = json.load(f)
            self.corrections.update(extra)
            logger.info(f"Loaded {len(extra)} extra corrections from {corrections_file}")

        # Build regex for efficient matching (case-insensitive)
        escaped = [re.escape(k) for k in sorted(self.corrections.keys(), key=len, reverse=True)]
        self._pattern = re.compile(r"\b(" + "|".join(escaped) + r")\b", re.IGNORECASE)

    def correct(self, text: str) -> str:
        """Apply misrecognition corrections to transcribed text."""
        text = self._pattern.sub(lambda m: self.corrections.get(m.group(0).lower(), m.group(0)), text)
        text = self._suppress_repetition(text)
        return text

    def _suppress_repetition(self, text: str) -> str:
        """Detect and suppress Whisper hallucination repetition loops."""
        match = REPETITION_PATTERN.search(text)
        if match:
            logger.warning(f"Repetition detected, suppressing: '{text[:80]}...'")
            # Keep just two instances of the repeated word
            word = match.group(1)
            return REPETITION_PATTERN.sub(f"{word} {word}", text)
        return text
