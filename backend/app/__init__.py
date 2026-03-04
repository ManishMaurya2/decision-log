"""
Application factory.

Keeping create_app() separate from module-level state means tests can
spin up isolated instances (e.g. with in-memory DBs) without side-effects.
"""
import logging
import sys
import os
from flask import Flask, send_file
from .db import close_db, init_db
from .routes import decisions_bp
from .auth import auth_bp
from .admin import admin_bp
from .errors import register_error_handlers


def create_app(config_overrides: dict | None = None) -> Flask:
    app = Flask(__name__)

    # ── Config ────────────────────────────────────────────────────────────────
    app.config["DATABASE"] = "decisions.db"
    app.config["JWT_SECRET"] = os.getenv("JWT_SECRET", "dev-secret-change-in-production")

    if config_overrides:
        app.config.update(config_overrides)

    # ── Logging ───────────────────────────────────────────────────────────────
    logging.basicConfig(
        stream=sys.stdout,
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    app.logger.setLevel(logging.INFO)

    # ── Extensions ────────────────────────────────────────────────────────────
    # CORS: allow the React dev server (and any origin in dev/test).
    @app.after_request
    def add_cors(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET,POST,PATCH,DELETE,OPTIONS"
        return response

    @app.route("/api/<path:p>", methods=["OPTIONS"])
    def options_handler(p):
        from flask import Response
        return Response(status=204)

    @app.route("/")
    def index():
        """Serve the frontend index.html"""
        frontend_path = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "index.html")
        if os.path.exists(frontend_path):
            return send_file(frontend_path)
        return {"error": "Frontend not found"}, 404

    # ── Teardown ──────────────────────────────────────────────────────────────
    app.teardown_appcontext(close_db)

    # ── Routes & error handlers ───────────────────────────────────────────────
    app.register_blueprint(auth_bp)
    app.register_blueprint(decisions_bp)
    app.register_blueprint(admin_bp)
    register_error_handlers(app)

    # ── DB bootstrap ──────────────────────────────────────────────────────────
    init_db(app)

    return app
