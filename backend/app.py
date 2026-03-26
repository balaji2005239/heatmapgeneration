"""
app.py — Flask application factory and entry point.

Run with:
    python app.py
or via:
    flask --app app run --debug
"""

import os
import logging
from flask import Flask
from flask_cors import CORS

from database.db import init_db
from routes.video_routes import bp as video_bp

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)


def create_app() -> Flask:
    """Application factory — create and configure the Flask app."""
    app = Flask(__name__)

    # ── Config ────────────────────────────────────────────────────────────────
    base_dir = os.path.dirname(os.path.abspath(__file__))

    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-in-production"),
        UPLOAD_FOLDER=os.path.join(base_dir, "uploads"),
        OUTPUT_FOLDER=os.path.join(base_dir, "outputs"),
        MAX_CONTENT_LENGTH=500 * 1024 * 1024,  # 500 MB max upload
    )

    # ── CORS — allow React dev server ─────────────────────────────────────────
    CORS(app, resources={r"/api/*": {"origins": ["http://localhost:5173", "http://localhost:3000"]}})

    # ── Database ──────────────────────────────────────────────────────────────
    init_db()

    # ── Routes ────────────────────────────────────────────────────────────────
    app.register_blueprint(video_bp)

    # Create upload/output directories
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["OUTPUT_FOLDER"], exist_ok=True)

    # ── Health check ──────────────────────────────────────────────────────────
    @app.get("/health")
    def health():
        return {"status": "ok", "version": "1.0.0"}

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
        # Disable reloader to avoid launching the pipeline twice during dev
        use_reloader=False,
    )
