#!/usr/bin/env python3
"""
ATC Transcriber Demo - Process a real ATC audio file through the full pipeline.
Usage: python3 demo/run_demo.py <audio_file.wav> [--seconds 60]
"""

import sys
import os
import time
import argparse
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.config import load_config
from src.audio.vad import VoiceActivityDetector
from src.audio.buffer import UtteranceBuffer
from src.audio.enhancer import AudioEnhancer
from src.transcription.engine import TranscriptionEngine
from src.nlp.postprocessor import ATCPostProcessor


# ANSI colors for terminal output
CYAN = "\033[96m"
GREEN = "\033[92m"
AMBER = "\033[93m"
RED = "\033[91m"
DIM = "\033[2m"
BOLD = "\033[1m"
RESET = "\033[0m"

SPEAKER_COLOR = {"TOWER": CYAN, "PILOT": GREEN, "UNKNOWN": DIM}


def load_audio(filepath: str, max_seconds: float = None) -> np.ndarray:
    """Load audio file and convert to 16kHz mono float32."""
    import subprocess
    import tempfile

    # Use ffmpeg to convert to 16kHz mono WAV
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()

    duration_args = ["-t", str(max_seconds)] if max_seconds else []

    subprocess.run(
        ["ffmpeg", "-y", "-i", filepath]
        + duration_args
        + ["-ar", "16000", "-ac", "1", "-f", "wav", tmp.name],
        capture_output=True,
    )

    # Read as float32
    import wave
    with wave.open(tmp.name, "rb") as wf:
        frames = wf.readframes(wf.getnframes())
        audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0

    os.unlink(tmp.name)
    return audio


def conf_bar(confidence: float) -> str:
    """Visual confidence indicator."""
    pct = int(confidence * 100)
    if pct >= 85:
        return f"{GREEN}{pct}%{RESET}"
    elif pct >= 70:
        return f"{AMBER}{pct}%{RESET}"
    else:
        return f"{RED}{pct}%{RESET}"


def main():
    parser = argparse.ArgumentParser(description="ATC Transcriber Demo")
    parser.add_argument("audio_file", help="Path to ATC audio file (WAV/MP3)")
    parser.add_argument("--seconds", type=float, default=60, help="Process first N seconds (default: 60)")
    parser.add_argument("--model", default=None, help="Override model name")
    args = parser.parse_args()

    print(f"\n{BOLD}{'='*70}{RESET}")
    print(f"{BOLD}  ATC RADIO TRANSCRIBER - DEMO{RESET}")
    print(f"{'='*70}\n")

    # Load config
    config = load_config()
    if args.model:
        config.transcription.model_name = args.model

    # Load audio
    print(f"Loading audio: {args.audio_file}")
    print(f"Processing first {args.seconds}s...")
    audio = load_audio(args.audio_file, max_seconds=args.seconds)
    duration = len(audio) / 16000
    print(f"Audio loaded: {duration:.1f}s, {len(audio)} samples\n")

    # Initialize pipeline components
    print(f"Loading model: {config.transcription.model_name}")
    engine = TranscriptionEngine(config.transcription)
    engine.load_model()

    vad = VoiceActivityDetector(config.vad)
    buffer = UtteranceBuffer(config.vad, 16000)
    enhancer = AudioEnhancer(config.enhancer)
    nlp = ATCPostProcessor()

    print(f"\n{BOLD}{'─'*70}{RESET}")
    print(f"{BOLD}  TRANSCRIPTION RESULTS{RESET}")
    print(f"{'─'*70}\n")

    # Process audio through pipeline
    chunk_size = int(16000 * 0.030)  # 30ms chunks
    results = []
    audio_offset = 0.0
    total_inference_ms = 0

    for i in range(0, len(audio), chunk_size):
        chunk = audio[i : i + chunk_size]
        if len(chunk) < chunk_size:
            break

        is_speech = vad.process_chunk(chunk)
        utterance = buffer.feed(chunk, is_speech)

        if utterance is not None:
            # Enhance
            enhanced = enhancer.enhance(utterance["audio"])

            # Transcribe
            result = engine.transcribe(enhanced)

            if not result.text.strip():
                continue

            # NLP post-process
            processed = nlp.process(result)
            processed["audio_offset_s"] = round(i / 16000, 1)
            processed["latency_ms"] = int(result.inference_time_s * 1000)
            total_inference_ms += processed["latency_ms"]
            results.append(processed)

            # Print formatted result
            offset = processed["audio_offset_s"]
            mins = int(offset // 60)
            secs = int(offset % 60)
            speaker = processed["speaker"]
            color = SPEAKER_COLOR.get(speaker, DIM)
            conf = conf_bar(processed["confidence"])
            latency = processed["latency_ms"]

            # Callsign highlight
            text = processed["display_text"]
            for cs in processed.get("callsigns", []):
                raw = cs.get("raw", "")
                if raw and raw in text:
                    text = text.replace(raw, f"{AMBER}{BOLD}{raw}{RESET}")

            print(
                f"  {DIM}{mins:02d}:{secs:02d}{RESET}  "
                f"{color}{BOLD}{speaker:7s}{RESET}  "
                f"[{conf}]  "
                f"{DIM}{latency:4d}ms{RESET}  "
                f"{text}"
            )

    # Flush remaining
    remaining = buffer.flush()
    if remaining:
        enhanced = enhancer.enhance(remaining["audio"])
        result = engine.transcribe(enhanced)
        if result.text.strip():
            processed = nlp.process(result)
            processed["audio_offset_s"] = round(len(audio) / 16000, 1)
            processed["latency_ms"] = int(result.inference_time_s * 1000)
            results.append(processed)
            total_inference_ms += processed["latency_ms"]

            offset = processed["audio_offset_s"]
            speaker = processed["speaker"]
            color = SPEAKER_COLOR.get(speaker, DIM)
            text = processed["display_text"]
            print(
                f"  {DIM}{int(offset//60):02d}:{int(offset%60):02d}{RESET}  "
                f"{color}{BOLD}{speaker:7s}{RESET}  "
                f"[{conf_bar(processed['confidence'])}]  "
                f"{DIM}{processed['latency_ms']:4d}ms{RESET}  "
                f"{text}"
            )

    # Summary
    print(f"\n{BOLD}{'─'*70}{RESET}")
    print(f"{BOLD}  SUMMARY{RESET}")
    print(f"{'─'*70}")
    print(f"  Audio processed:     {duration:.1f}s")
    print(f"  Transmissions found: {len(results)}")
    if results:
        tower = sum(1 for r in results if r["speaker"] == "TOWER")
        pilot = sum(1 for r in results if r["speaker"] == "PILOT")
        unknown = sum(1 for r in results if r["speaker"] == "UNKNOWN")
        avg_conf = np.mean([r["confidence"] for r in results])
        avg_latency = total_inference_ms / len(results)

        print(f"  Tower:               {tower}")
        print(f"  Pilot:               {pilot}")
        print(f"  Unknown:             {unknown}")
        print(f"  Avg confidence:      {avg_conf:.0%}")
        print(f"  Avg inference:       {avg_latency:.0f}ms")
        print(f"  Real-time factor:    {total_inference_ms / (duration * 1000):.3f}")

        # Show extracted callsigns
        all_callsigns = set()
        for r in results:
            for cs in r.get("callsigns", []):
                all_callsigns.add(cs.get("formatted", cs.get("raw", "")))
        if all_callsigns:
            print(f"  Callsigns detected:  {', '.join(sorted(all_callsigns))}")

    print(f"{'='*70}\n")


if __name__ == "__main__":
    main()
