#!/usr/bin/env python3
"""Benchmark Whisper models on this hardware for real-time viability."""

import sys
import time
import numpy as np


MODELS = [
    ("tiny", "float16"),
    ("base.en", "float16"),
    ("base.en", "int8_float16"),
    ("medium.en", "float16"),
    ("large-v3-turbo", "float16"),
]


def benchmark_model(model_name, compute_type, audio, n_runs=5):
    from faster_whisper import WhisperModel

    print(f"\n--- {model_name} ({compute_type}) ---")

    # Load
    t0 = time.time()
    try:
        model = WhisperModel(model_name, device="cuda", compute_type=compute_type)
    except Exception:
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
    load_time = time.time() - t0
    print(f"  Load time: {load_time:.1f}s")

    # Warm up
    segs, _ = model.transcribe(audio, language="en", beam_size=5)
    _ = list(segs)

    # Benchmark
    times = []
    for _ in range(n_runs):
        t0 = time.time()
        segs, info = model.transcribe(audio, language="en", beam_size=5)
        _ = list(segs)
        times.append(time.time() - t0)

    avg = np.mean(times)
    audio_dur = len(audio) / 16000
    rtf = avg / audio_dur

    print(f"  Audio duration: {audio_dur:.1f}s")
    print(f"  Avg inference:  {avg:.3f}s")
    print(f"  RTF:            {rtf:.3f} ({'REAL-TIME' if rtf < 1.0 else 'TOO SLOW'})")

    del model
    import gc; gc.collect()
    try:
        import torch; torch.cuda.empty_cache()
    except ImportError:
        pass

    return {"model": model_name, "compute": compute_type, "rtf": rtf, "avg_s": avg}


def main():
    duration = 5  # seconds of test audio
    if len(sys.argv) > 1:
        duration = int(sys.argv[1])

    print(f"Generating {duration}s test audio (white noise)...")
    audio = np.random.randn(16000 * duration).astype(np.float32) * 0.1

    results = []
    for model_name, compute_type in MODELS:
        try:
            r = benchmark_model(model_name, compute_type, audio)
            results.append(r)
        except Exception as e:
            print(f"  SKIPPED: {e}")

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"{'Model':<35} {'Compute':<15} {'RTF':>6} {'Viable?':>8}")
    print("-" * 60)
    for r in results:
        viable = "YES" if r["rtf"] < 0.8 else ("MAYBE" if r["rtf"] < 1.0 else "NO")
        print(f"{r['model']:<35} {r['compute']:<15} {r['rtf']:>6.3f} {viable:>8}")


if __name__ == "__main__":
    main()
