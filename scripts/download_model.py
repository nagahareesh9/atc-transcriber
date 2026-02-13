#!/usr/bin/env python3
"""Download and verify ATC-tuned Whisper model for faster-whisper."""

import sys
import time


def main():
    model_name = "jacktol/whisper-medium.en-fine-tuned-for-ATC-faster-whisper"
    if len(sys.argv) > 1:
        model_name = sys.argv[1]

    print(f"Downloading model: {model_name}")
    print("This may take a few minutes on first run...")

    from faster_whisper import WhisperModel

    start = time.time()
    try:
        model = WhisperModel(model_name, device="cuda", compute_type="float16")
        device = "cuda"
    except Exception:
        print("CUDA not available, loading on CPU...")
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
        device = "cpu"

    elapsed = time.time() - start
    print(f"Model loaded on {device} in {elapsed:.1f}s")

    # Quick verification with silence
    import numpy as np
    test_audio = np.zeros(16000, dtype=np.float32)  # 1 second silence
    segments, info = model.transcribe(test_audio, language="en")
    _ = list(segments)  # consume iterator
    print(f"Verification passed. Language detected: {info.language}")
    print("Model is ready for use.")


if __name__ == "__main__":
    main()
