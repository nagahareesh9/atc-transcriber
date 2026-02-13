#!/bin/bash
# ATC Transcriber - Jetson Setup Script
# Run once to install system dependencies

set -e

echo "=== ATC Transcriber - Jetson Setup ==="

# System packages for audio
echo "Installing system dependencies..."
sudo apt-get update -qq
sudo apt-get install -y -qq portaudio19-dev alsa-utils

# Verify Python dependencies
echo ""
echo "Verifying Python packages..."
python3 -c "from faster_whisper import WhisperModel; print('  faster-whisper: OK')" || {
    echo "  Installing faster-whisper..."
    pip3 install faster-whisper
}

python3 -c "from flask_socketio import SocketIO; print('  Flask-SocketIO: OK')" || {
    echo "  Installing Flask-SocketIO..."
    pip3 install Flask Flask-SocketIO
}

python3 -c "import sounddevice; print('  sounddevice: OK')" || {
    echo "  Installing sounddevice..."
    pip3 install sounddevice
}

python3 -c "import yaml; print('  PyYAML: OK')" || {
    echo "  Installing PyYAML..."
    pip3 install PyYAML
}

# Create recordings directory
mkdir -p /home/naga/atc-transcriber/recordings

# List audio devices
echo ""
echo "Audio input devices:"
python3 -c "
import sounddevice as sd
for i, d in enumerate(sd.query_devices()):
    if d['max_input_channels'] > 0:
        print(f'  [{i}] {d[\"name\"]} (inputs: {d[\"max_input_channels\"]}, rate: {d[\"default_samplerate\"]})')
"

echo ""
echo "=== Setup complete ==="
echo "Next steps:"
echo "  1. Plug in USB audio interface"
echo "  2. Run: python3 scripts/download_model.py"
echo "  3. Run: python3 main.py"
echo "  4. Open http://localhost:8080 in your browser"
