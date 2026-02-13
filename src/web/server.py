import logging

from flask import Flask
from flask_socketio import SocketIO

from src.core.config import AppConfig

logger = logging.getLogger(__name__)


def create_app(config: AppConfig, pipeline) -> tuple:
    """Flask + SocketIO application factory."""
    import os
    static_dir = os.path.join(os.path.dirname(__file__), "static")
    template_dir = os.path.join(os.path.dirname(__file__), "templates")

    app = Flask(
        __name__,
        static_folder=static_dir,
        template_folder=template_dir,
    )
    app.config["SECRET_KEY"] = "atc-transcriber"

    socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

    # Register HTTP routes
    from src.web.routes import register_routes
    register_routes(app, config, pipeline)

    # Register WebSocket events
    from src.web.events import register_events
    register_events(socketio, pipeline)

    # Push transcripts to all connected WebSocket clients
    def on_transcript(data):
        socketio.emit("transcript", {
            "timestamp": data.get("timestamp", ""),
            "text": data.get("text", ""),
            "display_text": data.get("display_text", ""),
            "raw_text": data.get("raw_text", ""),
            "callsigns": data.get("callsigns", []),
            "speaker": data.get("speaker", "UNKNOWN"),
            "confidence": data.get("confidence", 0),
            "latency_ms": data.get("latency_ms", 0),
            "audio_duration_s": data.get("audio_duration_s", 0),
        })

    pipeline.event_bus.subscribe("transcript_ready", on_transcript)

    return app, socketio
