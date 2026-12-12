"""CampusDesk application factory."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from flask import Flask, jsonify

from campusdesk.config import config_for
from campusdesk.services.ai import DisabledAIProvider, GeminiProvider
from campusdesk.services.attachments import AttachmentRegistry
from campusdesk.routes import bp


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def create_app(config_name: str | None = None, test_config: dict | None = None) -> Flask:
    """Create an app with paths anchored to the project, not the shell cwd."""
    app = Flask(
        __name__,
        template_folder=str(PROJECT_ROOT / "templates"),
        static_folder=str(PROJECT_ROOT / "static"),
        static_url_path="/static",
    )
    selected = config_for(config_name or os.getenv("APP_ENV", "development"))
    app.config.from_object(selected)
    app.config["PROJECT_ROOT"] = PROJECT_ROOT
    app.config["FAQ_PATH"] = PROJECT_ROOT / "data" / "faq.json"
    app.config["STATIC_DIR"] = PROJECT_ROOT / "static"
    if test_config:
        app.config.update(test_config)
    selected.validate(app.config)

    logging.basicConfig(level=app.config["LOG_LEVEL"], format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app.logger.setLevel(app.config["LOG_LEVEL"])

    app.extensions["attachments"] = AttachmentRegistry()
    api_key = app.config.get("GEMINI_API_KEY")
    app.extensions["ai_provider"] = (
        GeminiProvider(api_key=api_key, model=app.config["GEMINI_MODEL"])
        if api_key
        else DisabledAIProvider()
    )
    app.register_blueprint(bp)

    @app.errorhandler(413)
    def request_too_large(_error):
        return jsonify(error={"code": "upload_too_large", "message": "The uploaded file exceeds the size limit."}), 413

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify(error={"code": "not_found", "message": "The requested page was not found."}), 404

    @app.errorhandler(500)
    def internal_error(_error):
        app.logger.error("Unhandled server error")
        return jsonify(error={"code": "internal_error", "message": "Something went wrong. Please try again."}), 500

    return app

