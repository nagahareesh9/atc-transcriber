import logging
from flask_socketio import SocketIO, emit

logger = logging.getLogger(__name__)


def register_events(socketio: SocketIO, pipeline):

    @socketio.on("connect")
    def on_connect():
        logger.debug("WebSocket client connected")
        emit("status", {"connected": True, "model": pipeline.config.transcription.model_name})

    @socketio.on("disconnect")
    def on_disconnect():
        logger.debug("WebSocket client disconnected")
