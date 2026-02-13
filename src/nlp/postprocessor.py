import logging
from pathlib import Path

import numpy as np

from src.nlp.callsigns import CallsignExtractor
from src.nlp.dictionary import AviationDictionary
from src.nlp.numbers import AviationNumberNormalizer
from src.nlp.speaker import SpeakerDetector

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent.parent / "data" / "reference"


class ATCPostProcessor:
    """
    Master post-processing pipeline for ATC transcriptions.

    Processing order:
    1. Misrecognition correction
    2. Callsign extraction (before number normalization changes them)
    3. Speaker classification (tower vs pilot)
    4. Number formatting for display
    5. Confidence computation
    """

    def __init__(self):
        corrections_file = DATA_DIR / "misrecognitions.json"
        airlines_file = DATA_DIR / "airlines.json"

        self.dictionary = AviationDictionary(
            str(corrections_file) if corrections_file.exists() else None
        )
        self.callsign_extractor = CallsignExtractor(
            str(airlines_file) if airlines_file.exists() else None
        )
        self.number_normalizer = AviationNumberNormalizer()
        self.speaker_detector = SpeakerDetector()

    def process(self, result) -> dict:
        """Process a TranscriptionResult into a rich transcript entry."""
        raw_text = result.text

        # 1. Fix known misrecognitions
        corrected = self.dictionary.correct(raw_text)

        # 2. Extract callsigns
        callsigns = self.callsign_extractor.extract(corrected)

        # 3. Detect speaker role
        speaker = self.speaker_detector.classify(corrected)

        # 4. Format display text (numbers, frequencies, runways)
        display_text = self.number_normalizer.format_for_display(corrected)

        # 5. Compute confidence from segment log probabilities
        avg_logprob = -1.0
        if result.segments:
            logprobs = [s["avg_logprob"] for s in result.segments if s.get("avg_logprob")]
            if logprobs:
                avg_logprob = float(np.mean(logprobs))
        confidence = round(float(np.exp(avg_logprob)), 3)

        return {
            "raw_text": raw_text,
            "text": corrected,
            "display_text": display_text,
            "callsigns": callsigns,
            "speaker": speaker,
            "confidence": confidence,
            "avg_logprob": round(avg_logprob, 3),
            "segments": result.segments,
            "inference_time_s": result.inference_time_s,
        }
