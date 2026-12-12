"""CampusDesk application factory."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from flask import Flask, jsonify, request
from flask_login import current_user
from flask_wtf.csrf import CSRFError
from sqlalchemy import event
from werkzeug.exceptions import TooManyRequests

from campusdesk.config import config_for
from campusdesk.extensions import csrf, db, limiter, login_manager, migrate
from campusdesk.models import User
from campusdesk.services.ai import DisabledAIProvider, GeminiProvider
from campusdesk.routes import bp
from campusdesk.auth import auth_bp
from campusdesk.conversations import conversations_bp


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def create_app(config_name: str | None = None, test_config: dict | None = None) -> Flask:
    """Create an app with paths anchored to the project, not the shell cwd."""
    app = Flask(
        __name__,
        instance_path=str(PROJECT_ROOT / "instance"),
        template_folder=str(PROJECT_ROOT / "templates"),
        static_folder=str(PROJECT_ROOT / "static"),
        static_url_path="/static",
    )
    selected = config_for(config_name or os.getenv("APP_ENV", "development"))
    app.config.from_object(selected)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    database_url = app.config.get("DATABASE_URL")
    if database_url:
        if database_url.startswith("postgres://"):
            database_url = "postgresql+psycopg://" + database_url.removeprefix("postgres://")
        elif database_url.startswith("postgresql://"):
            database_url = "postgresql+psycopg://" + database_url.removeprefix("postgresql://")
        app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    else:
        sqlite_path = (Path(app.instance_path) / "campusdesk.sqlite3").as_posix()
        app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{sqlite_path}"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
    app.config["PROJECT_ROOT"] = PROJECT_ROOT
    app.config["FAQ_PATH"] = PROJECT_ROOT / "data" / "faq.json"
    app.config["STATIC_DIR"] = PROJECT_ROOT / "static"
    configured_storage = app.config.get("DOCUMENT_STORAGE_PATH")
    storage_path = Path(configured_storage) if configured_storage else Path(app.instance_path) / "private_documents"
    if not storage_path.is_absolute():
        storage_path = PROJECT_ROOT / storage_path
    app.config["DOCUMENT_STORAGE_PATH"] = storage_path.resolve()
    if test_config:
        app.config.update(test_config)
        configured_storage = app.config.get("DOCUMENT_STORAGE_PATH")
        storage_path = Path(configured_storage) if configured_storage else Path(app.instance_path) / "private_documents"
        if not storage_path.is_absolute():
            storage_path = PROJECT_ROOT / storage_path
        app.config["DOCUMENT_STORAGE_PATH"] = storage_path.resolve()
    Path(app.config["DOCUMENT_STORAGE_PATH"]).mkdir(parents=True, exist_ok=True, mode=0o700)
    selected.validate(app.config)

    logging.basicConfig(level=app.config["LOG_LEVEL"], format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app.logger.setLevel(app.config["LOG_LEVEL"])

    db.init_app(app)
    with app.app_context():
        engine = db.engine
        if engine.dialect.name == "sqlite":
            @event.listens_for(engine, "connect")
            def _enable_sqlite_foreign_keys(connection, _record):
                cursor = connection.cursor()
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()
    migrate.init_app(app, db, directory=str(PROJECT_ROOT / "migrations"))
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.session_protection = app.config["SESSION_PROTECTION"]
    limiter.init_app(app)
    api_key = app.config.get("GEMINI_API_KEY")
    app.extensions["ai_provider"] = (
        GeminiProvider(api_key=api_key, model=app.config["GEMINI_MODEL"])
        if api_key
        else DisabledAIProvider()
    )
    app.register_blueprint(auth_bp)
    app.register_blueprint(bp)
    app.register_blueprint(conversations_bp)

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, user_id)

    @login_manager.unauthorized_handler
    def unauthorized():
        if request.path.startswith("/api/") or request.path in {
            "/chat", "/upload", "/upload-image", "/clear-attachments", "/pdf-action"
        }:
            return jsonify(success=False, error={"code": "authentication_required", "message": "Sign in to continue."}), 401
        from flask import redirect, url_for

        return redirect(url_for("auth.login"))

    @app.errorhandler(CSRFError)
    def csrf_error(_error):
        return jsonify(success=False, error={"code": "csrf_failed", "message": "The form expired. Refresh the page and try again."}), 400

    @app.errorhandler(TooManyRequests)
    def rate_limited(_error):
        return jsonify(success=False, error={"code": "rate_limited", "message": "Too many attempts. Wait a minute and try again."}), 429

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

    from campusdesk.admin import register_admin_commands

    register_admin_commands(app)

    return app

