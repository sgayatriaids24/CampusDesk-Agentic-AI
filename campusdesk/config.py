"""Environment-specific settings and startup validation."""

from __future__ import annotations

import os
import secrets
from datetime import timedelta


class BaseConfig:
    APP_ENV = "development"
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", str(16 * 1024 * 1024)))
    MAX_PDF_PAGES = int(os.getenv("MAX_PDF_PAGES", "250"))
    MAX_IMAGE_SIZE = int(os.getenv("MAX_IMAGE_SIZE", str(8 * 1024 * 1024)))
    DOCUMENT_STORAGE_PATH = os.getenv("DOCUMENT_STORAGE_PATH")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    DATABASE_URL = os.getenv("DATABASE_URL")
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    SESSION_PROTECTION = "strong"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_REFRESH_EACH_REQUEST = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False
    JSON_SORT_KEYS = False

    @classmethod
    def validate(cls, config: dict) -> None:
        if config["MAX_CONTENT_LENGTH"] <= 0:
            raise ValueError("MAX_CONTENT_LENGTH must be a positive integer.")
        if config["MAX_PDF_PAGES"] < 1:
            raise ValueError("MAX_PDF_PAGES must be a positive integer.")
        if config["MAX_IMAGE_SIZE"] < 1:
            raise ValueError("MAX_IMAGE_SIZE must be a positive integer.")
        if not config["GEMINI_MODEL"].strip():
            raise ValueError("GEMINI_MODEL must not be empty.")
        if config["MAX_CONTENT_LENGTH"] < config["MAX_IMAGE_SIZE"]:
            raise ValueError("MAX_CONTENT_LENGTH must be at least MAX_IMAGE_SIZE.")
        if not config.get("SQLALCHEMY_DATABASE_URI"):
            raise ValueError("A database URL is required.")
        if not config.get("RATELIMIT_STORAGE_URI"):
            raise ValueError("RATELIMIT_STORAGE_URI must not be empty.")


class DevelopmentConfig(BaseConfig):
    APP_ENV = "development"


class TestingConfig(BaseConfig):
    APP_ENV = "test"
    TESTING = True
    SECRET_KEY = "test-only-signing-key"
    LOG_LEVEL = "WARNING"
    WTF_CSRF_ENABLED = False
    RATELIMIT_ENABLED = False


class ProductionConfig(BaseConfig):
    APP_ENV = "production"
    SESSION_COOKIE_SECURE = True

    @classmethod
    def validate(cls, config: dict) -> None:
        super().validate(config)
        secret = os.getenv("SECRET_KEY")
        if not secret or len(secret) < 32:
            raise ValueError("Production requires SECRET_KEY with at least 32 characters.")
        if config["RATELIMIT_STORAGE_URI"].startswith("memory://"):
            raise ValueError("Production requires shared rate-limit storage; configure RATELIMIT_STORAGE_URI.")
        if config["MAX_CONTENT_LENGTH"] > 100 * 1024 * 1024:
            raise ValueError("MAX_CONTENT_LENGTH must be at most 100 MiB.")


CONFIGS = {
    "development": DevelopmentConfig,
    "test": TestingConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def config_for(name: str):
    try:
        return CONFIGS[name.lower()]
    except (AttributeError, KeyError) as error:
        raise ValueError("APP_ENV must be one of: development, test, production.") from error

