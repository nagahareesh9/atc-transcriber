#!/usr/bin/env python3
"""ATC Radio Transcription System - Entry Point"""

import argparse
import logging
import signal
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.core.config import load_config
from src.core.pipeline import TranscriptionPipeline


def setup_logging(debug: bool = False):
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    # Suppress noisy loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)


def main():
    parser = argparse.ArgumentParser(description="ATC Radio Transcription System")
    parser.add_argument("--config", default=None, help="Path to config YAML")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    parser.add_argument("--no-web", action="store_true", help="Disable web UI")
    parser.add_argument("--no-hotspot", action="store_true", help="Disable WiFi hotspot")
    parser.add_argument(
        "--list-devices", action="store_true", help="List audio devices and exit"
    )
    args = parser.parse_args()

    setup_logging(args.debug)
    logger = logging.getLogger("atc")

    # List devices mode
    if args.list_devices:
        from src.audio.capture import AudioCapture
        print("\nAvailable audio input devices:")
        for dev in AudioCapture.list_devices():
            print(f"  [{dev['index']}] {dev['name']} (inputs: {dev['inputs']}, rate: {dev['rate']})")
        return

    # Load config
    config = load_config(args.config)
    if args.no_hotspot:
        config.hotspot.enabled = False

    logger.info("=" * 60)
    logger.info("  ATC Radio Transcription System")
    logger.info(f"  Model: {config.transcription.model_name}")
    logger.info(f"  Device: {config.transcription.device} ({config.transcription.compute_type})")
    logger.info("=" * 60)

    # Create pipeline
    pipeline = TranscriptionPipeline(config)

    # Setup graceful shutdown
    def shutdown(sig, frame):
        logger.info(f"Received signal {sig}, shutting down...")
        pipeline.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # Start WiFi hotspot
    if config.hotspot.enabled:
        from src.network.hotspot import HotspotManager
        hotspot = HotspotManager(config.hotspot)
        try:
            hotspot.start()
            logger.info(f"WiFi hotspot '{config.hotspot.ssid}' active")
        except Exception:
            logger.exception("Failed to start WiFi hotspot (continuing without it)")

    # Start pipeline
    pipeline.start()

    # Start web server
    if not args.no_web:
        from src.web.server import create_app
        app, socketio = create_app(config, pipeline)
        logger.info(f"Web UI at http://{config.web.host}:{config.web.port}")
        socketio.run(
            app,
            host=config.web.host,
            port=config.web.port,
            debug=False,
            use_reloader=False,
            allow_unsafe_werkzeug=True,
        )
    else:
        # No web server — just keep running
        logger.info("Running without web UI. Press Ctrl+C to stop.")
        try:
            signal.pause()
        except AttributeError:
            # Windows fallback
            while True:
                import time
                time.sleep(1)


if __name__ == "__main__":
    main()
