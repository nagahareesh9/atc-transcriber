import json
import time
from dataclasses import asdict
from pathlib import Path

from flask import render_template, jsonify, send_file, request

from src.core.config import AppConfig
from src.recording.session import SessionManager


def register_routes(app, config: AppConfig, pipeline):

    @app.route("/")
    def live():
        return render_template("live.html", config=config)

    @app.route("/review")
    def review():
        sessions = SessionManager.list_sessions(config.recording.base_dir)
        return render_template("review.html", sessions=sessions)

    @app.route("/session/<path:session_dir>")
    def session_detail(session_dir):
        session_path = Path(session_dir)
        metadata = {}
        transcripts = []
        meta_file = session_path / "metadata.json"
        transcript_file = session_path / "transcript.json"
        if meta_file.exists():
            with open(meta_file) as f:
                metadata = json.load(f)
        if transcript_file.exists():
            with open(transcript_file) as f:
                transcripts = json.load(f)
        return render_template(
            "session.html",
            metadata=metadata,
            transcripts=transcripts,
            session_dir=str(session_dir),
        )

    @app.route("/api/audio/<path:filepath>")
    def serve_audio(filepath):
        return send_file(filepath, mimetype="audio/wav")

    @app.route("/api/status")
    def status():
        return jsonify({
            "model": config.transcription.model_name,
            "device": config.transcription.device,
            "compute_type": config.transcription.compute_type,
            "recording": pipeline.session_manager.recorder.is_recording,
            "uptime_s": round(time.time() - pipeline.start_time, 1),
        })

    @app.route("/api/config", methods=["GET"])
    def get_config():
        return jsonify(asdict(config))
