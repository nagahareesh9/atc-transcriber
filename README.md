# ATC Radio Transcriber

Real-time Air Traffic Control radio transcription system running on NVIDIA Jetson Orin Nano Super. Converts ATC radio communications into text using AI-enhanced speech recognition fine-tuned for aviation phraseology.

Built for GA (General Aviation) pilots who want a scrolling text transcript of radio communications during flight — entirely offline, no internet required.

## How It Works

```
Headset → Audio Adapter Cable → USB Sound Card → Jetson Orin Nano Super
                                                        │
                                    ┌───────────────────┤
                                    │                   │
                              Audio Recorder      Silero VAD (CPU)
                              (WAV to disk)             │
                                                 Utterance Buffer
                                                 (segments speech)
                                                        │
                                                 Audio Enhancer
                                                 (bandpass 300-3400Hz)
                                                        │
                                                 faster-whisper (GPU)
                                                 ATC-tuned Whisper model
                                                        │
                                                 NLP Post-Processor
                                                 (callsigns, numbers, speaker ID)
                                                        │
                                            ┌───────────┴───────────┐
                                       WebSocket push          JSON transcript
                                            │                  (per session)
                                      Flask-SocketIO
                                            │
                                    WiFi Hotspot (AP)
                                            │
                                   Phone/iPad browser
```

## Features

- **Real-time transcription** — live scrolling transcript of ATC radio with <500ms latency
- **ATC-tuned AI model** — Whisper fine-tuned on real ATC audio (84% more accurate than base Whisper on aviation speech)
- **Aviation NLP** — automatic callsign extraction, number normalization (`runway two seven left` → `runway 27L`), speaker detection (Tower vs Pilot)
- **Fully offline** — runs entirely on-device, no internet needed at altitude
- **Flight recording** — records all audio + timestamped transcripts for post-flight review
- **Cockpit-friendly UI** — dark theme, large fonts, high contrast, mobile-optimized
- **WiFi hotspot** — Jetson creates its own WiFi network; view transcript on your phone/iPad

## Hardware Requirements

| Component | Recommended | Notes |
|-----------|-------------|-------|
| **Compute** | NVIDIA Jetson Orin Nano Super (8GB) | 1024 CUDA cores, 67 TOPS, 7-15W |
| **Audio adapter** | [Stratus Audio Cable](https://appareo.com/aviation/aviation-speech-recognition-system/) ($50) or [Nflightcam Audio Cable](https://www.nflightcam.com/products/smartphone-audio-cable) ($40) | Taps headset audio without disrupting comms |
| **USB sound card** | Any USB audio interface with 3.5mm input | $5-15, must support 16kHz mono input |
| **Power** | USB-C from aircraft USB port or 12V adapter | 15W max draw |
| **Display** | Your existing phone or iPad | Connects to Jetson's WiFi hotspot |

### Headset Compatibility

- **GA dual-plug (PJ-055/PJ-068)** — standard Cessna/Piper, works with all listed audio cables
- **LEMO** — needs LEMO-to-dual-plug adapter
- **U-174 (helicopter)** — needs U-174 adapter variant

## Quick Start

### 1. Clone and setup

```bash
git clone https://github.com/nagahareesh9/atc-transcriber.git
cd atc-transcriber

# Install system dependencies (run once)
bash scripts/setup_jetson.sh
```

### 2. Download the ATC-tuned model

```bash
# Downloads ~3GB model, takes a few minutes on first run
python3 scripts/download_model.py
```

### 3. Connect audio hardware

Plug your USB sound card into the Jetson. Verify detection:

```bash
python3 main.py --list-devices
```

You should see your USB audio device listed. If the device name doesn't contain "USB", update `audio.device_name_pattern` in `config/default.yaml` to match your device name.

### 4. Run

```bash
python3 main.py
```

### 5. View transcript

Open `http://localhost:8080` in your browser (or `http://10.42.0.1:8080` if using WiFi hotspot).

## Configuration

All settings are in `config/default.yaml`:

```yaml
audio:
  device_index: null            # null = auto-detect USB audio device
  device_name_pattern: "USB"    # Match device name containing this string
  sample_rate: 16000
  chunk_duration_ms: 30

vad:
  threshold: 0.35               # VAD confidence (lower = more sensitive)
  min_silence_duration_ms: 300  # Silence needed to end an utterance
  min_speech_duration_ms: 250   # Ignore utterances shorter than this

transcription:
  model_name: "jacktol/whisper-medium.en-fine-tuned-for-ATC-faster-whisper"
  device: "cuda"
  compute_type: "float16"       # float16, int8_float16, int8
  beam_size: 5

enhancer:
  enabled: true
  bandpass_low_hz: 300          # VHF AM radio low cutoff
  bandpass_high_hz: 3400        # VHF AM radio high cutoff

recording:
  enabled: true
  base_dir: "/home/naga/atc-transcriber/recordings"

web:
  host: "0.0.0.0"
  port: 8080

hotspot:
  enabled: false                # Set true to create WiFi AP
  ssid: "ATC-Transcriber"
  password: "flyright1"
```

### Environment Variable Overrides

Any setting can be overridden via environment variables with the `ATC_` prefix:

```bash
ATC_TRANSCRIPTION_DEVICE=cpu python3 main.py         # Force CPU inference
ATC_AUDIO_DEVICE_INDEX=3 python3 main.py              # Use specific audio device
ATC_WEB_PORT=9090 python3 main.py                     # Change web UI port
```

## Model Selection

| Model | WER on ATC | Speed (RTF) | VRAM | Best For |
|-------|-----------|-------------|------|----------|
| `jacktol/whisper-medium.en-fine-tuned-for-ATC-faster-whisper` | ~15% | ~0.08 | ~3GB | **Default** — best balance |
| `base.en` | ~40% | ~0.01 | ~1GB | Orin Nano with limited VRAM |
| `large-v3-turbo` | ~25% | ~0.15 | ~5GB | General purpose, not ATC-tuned |

Run the benchmark script to test on your hardware:

```bash
python3 scripts/benchmark.py
```

To use a different model, update `transcription.model_name` in `config/default.yaml`.

## WiFi Hotspot (In-Flight Use)

To use in the cockpit without an existing WiFi network:

1. Set `hotspot.enabled: true` in `config/default.yaml`
2. Start the system: `python3 main.py`
3. Connect your phone/iPad to the **"ATC-Transcriber"** WiFi network (password: `flyright1`)
4. Open `http://10.42.0.1:8080`

## Auto-Start on Boot

```bash
sudo cp systemd/atc-transcriber.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable atc-transcriber
sudo systemctl start atc-transcriber

# Check status
sudo systemctl status atc-transcriber

# View logs
journalctl -u atc-transcriber -f
```

## Post-Flight Review

After landing, navigate to `http://localhost:8080/review` to browse recorded sessions.

Each session includes:
- **Audio playback** with synchronized transcript highlighting
- **Click any transcript** to seek to that moment in the audio
- **Playback speed controls** (1x, 1.5x, 2x)

Recordings are stored in:
```
recordings/
  2026-02-12/
    session_140523/
      audio.wav           # Full session audio (16-bit PCM, 16kHz, ~115MB/hr)
      transcript.json     # Timestamped transcripts with audio offsets
      metadata.json       # Session metadata (duration, count)
```

## NLP Post-Processing

The system automatically processes transcriptions with aviation-specific NLP:

### Number Normalization
| Spoken | Display |
|--------|---------|
| `runway two seven left` | `runway 27L` |
| `squawk one two zero zero` | `squawk 1200` |
| `heading two seven zero` | `heading 270` |
| `flight level three five zero` | `FL350` |
| `one two three point four five` | `123.45` |
| `altimeter two niner niner two` | `altimeter 29.92` |

### Callsign Extraction
- Airline callsigns: `United 437`, `Southwest 1234`
- N-numbers: `N12345`, `November 1 2 3 4 5`
- GA type + tail: `Cessna 34 Alpha`, `Skyhawk 21 Kilo`

### Speaker Detection
- **TOWER** — "cleared to land", "taxi to", "hold short", "contact departure"
- **PILOT** — "roger", "wilco", "with you", "request", "traffic in sight"

### Misrecognition Correction
Fixes common Whisper errors on aviation terms:
- `arthur` → `Alpha`, `brother` → `Bravo`, `sarah` → `Sierra`
- `squak` → `squawk`, `rodger` → `roger`

## Project Structure

```
atc-transcriber/
├── main.py                          # Entry point
├── config/
│   └── default.yaml                 # All configuration
├── src/
│   ├── core/
│   │   ├── config.py                # YAML config loader + dataclasses
│   │   ├── pipeline.py              # Main orchestrator
│   │   └── events.py                # Internal pub/sub event bus
│   ├── audio/
│   │   ├── capture.py               # USB audio via sounddevice
│   │   ├── vad.py                   # Silero VAD wrapper
│   │   ├── buffer.py                # Utterance segmentation state machine
│   │   └── enhancer.py              # Bandpass + AGC + noise gate
│   ├── transcription/
│   │   ├── engine.py                # faster-whisper GPU inference
│   │   └── prompt.py                # Aviation initial_prompt builder
│   ├── nlp/
│   │   ├── postprocessor.py         # Master NLP pipeline
│   │   ├── callsigns.py             # Callsign extraction
│   │   ├── numbers.py               # Aviation number normalization
│   │   ├── speaker.py               # Tower vs pilot classification
│   │   └── dictionary.py            # Misrecognition corrections
│   ├── recording/
│   │   ├── recorder.py              # WAV writer (background thread)
│   │   └── session.py               # Flight session manager
│   ├── web/
│   │   ├── server.py                # Flask + SocketIO app factory
│   │   ├── routes.py                # HTTP routes
│   │   ├── events.py                # WebSocket handlers
│   │   ├── static/css/cockpit.css   # Dark cockpit theme
│   │   ├── static/js/live.js        # Live transcript page
│   │   ├── static/js/review.js      # Session playback page
│   │   └── templates/               # HTML templates
│   └── network/
│       └── hotspot.py               # WiFi AP via NetworkManager
├── data/reference/
│   ├── airlines.json                # ICAO callsign mapping
│   └── misrecognitions.json         # Known Whisper ATC errors
├── scripts/
│   ├── setup_jetson.sh              # System dependency setup
│   ├── download_model.py            # Download ATC model
│   └── benchmark.py                 # Model benchmarking
└── systemd/
    └── atc-transcriber.service      # Auto-start service
```

## Command Line Options

```
python3 main.py [OPTIONS]

  --config PATH     Path to config YAML (default: config/default.yaml)
  --debug           Enable debug logging
  --no-web          Run without web UI (transcripts logged to console only)
  --no-hotspot      Disable WiFi hotspot even if enabled in config
  --list-devices    List audio input devices and exit
```

## Technical Details

### Audio Pipeline
1. **Capture** — sounddevice InputStream at 16kHz, 30ms chunks
2. **VAD** — Silero Voice Activity Detection on CPU (<1ms per chunk)
3. **Buffer** — state machine segments speech into complete utterances
4. **Enhance** — FFT bandpass filter (300-3400Hz matching VHF AM bandwidth) + noise gate + AGC
5. **Transcribe** — faster-whisper with CTranslate2 backend on GPU
6. **NLP** — callsign extraction, number normalization, speaker classification

### Why These Choices
- **faster-whisper** over whisper.cpp — Python-native, 4x faster than vanilla Whisper, direct HuggingFace model loading
- **Silero VAD** over Whisper's internal VAD — finer-grained control over utterance boundaries
- **sounddevice** over PyAudio — NumPy-native callbacks, lower latency
- **Flask-SocketIO** — real-time WebSocket push to browser, lightweight

## License

MIT
