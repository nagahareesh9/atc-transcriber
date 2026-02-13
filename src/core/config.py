import os
import yaml
from dataclasses import dataclass, field, asdict
from typing import Optional
from pathlib import Path


@dataclass
class AudioConfig:
    device_index: Optional[int] = None
    device_name_pattern: str = "USB"
    sample_rate: int = 16000
    channels: int = 1
    chunk_duration_ms: int = 30


@dataclass
class VADConfig:
    threshold: float = 0.35
    min_silence_duration_ms: int = 300
    speech_pad_ms: int = 400
    min_speech_duration_ms: int = 250
    max_utterance_duration_s: float = 30.0


@dataclass
class TranscriptionConfig:
    model_name: str = "jacktol/whisper-medium.en-fine-tuned-for-ATC-faster-whisper"
    device: str = "cuda"
    compute_type: str = "float16"
    beam_size: int = 5
    language: str = "en"
    initial_prompt_mode: str = "aviation"
    custom_prompt: str = ""


@dataclass
class EnhancerConfig:
    enabled: bool = True
    bandpass_low_hz: int = 300
    bandpass_high_hz: int = 3400
    agc_target_rms: float = 0.15
    noise_gate_percentile: int = 30


@dataclass
class RecordingConfig:
    enabled: bool = True
    base_dir: str = "/home/naga/atc-transcriber/recordings"
    format: str = "wav"
    auto_start: bool = True
    auto_stop_silence_s: float = 300.0
    max_file_size_mb: int = 500


@dataclass
class WebConfig:
    host: str = "0.0.0.0"
    port: int = 8080
    debug: bool = False
    max_transcript_history: int = 200


@dataclass
class HotspotConfig:
    enabled: bool = False
    ssid: str = "ATC-Transcriber"
    password: str = "flyright1"
    ip_address: str = "10.42.0.1"
    channel: int = 6


@dataclass
class AppConfig:
    audio: AudioConfig = field(default_factory=AudioConfig)
    vad: VADConfig = field(default_factory=VADConfig)
    transcription: TranscriptionConfig = field(default_factory=TranscriptionConfig)
    enhancer: EnhancerConfig = field(default_factory=EnhancerConfig)
    recording: RecordingConfig = field(default_factory=RecordingConfig)
    web: WebConfig = field(default_factory=WebConfig)
    hotspot: HotspotConfig = field(default_factory=HotspotConfig)

    def to_dict(self):
        return asdict(self)


def _merge_dict(base: dict, override: dict) -> dict:
    """Recursively merge override dict into base dict."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _merge_dict(base[key], value)
        else:
            base[key] = value
    return base


def _apply_env_overrides(data: dict, prefix: str = "ATC") -> dict:
    """Apply environment variable overrides. e.g. ATC_AUDIO_SAMPLE_RATE=44100"""
    for key, value in os.environ.items():
        if not key.startswith(prefix + "_"):
            continue
        parts = key[len(prefix) + 1:].lower().split("_", 1)
        if len(parts) == 2:
            section, param = parts
            if section in data and param in data[section]:
                target_type = type(data[section][param])
                if target_type == bool:
                    data[section][param] = value.lower() in ("true", "1", "yes")
                elif target_type == int:
                    data[section][param] = int(value)
                elif target_type == float:
                    data[section][param] = float(value)
                else:
                    data[section][param] = value
    return data


def load_config(path: str = None) -> AppConfig:
    """Load configuration from YAML file with environment variable overrides."""
    if path is None:
        path = os.environ.get(
            "ATC_CONFIG",
            str(Path(__file__).parent.parent.parent / "config" / "default.yaml")
        )

    defaults = asdict(AppConfig())

    if os.path.exists(path):
        with open(path, "r") as f:
            file_data = yaml.safe_load(f) or {}
        _merge_dict(defaults, file_data)

    _apply_env_overrides(defaults)

    return AppConfig(
        audio=AudioConfig(**defaults["audio"]),
        vad=VADConfig(**defaults["vad"]),
        transcription=TranscriptionConfig(**defaults["transcription"]),
        enhancer=EnhancerConfig(**defaults["enhancer"]),
        recording=RecordingConfig(**defaults["recording"]),
        web=WebConfig(**defaults["web"]),
        hotspot=HotspotConfig(**defaults["hotspot"]),
    )
