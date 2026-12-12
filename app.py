"""Local startup compatibility shim: ``python app.py``."""

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

from campusdesk import create_app  # noqa: E402
app = create_app()


if __name__ == "__main__":
    if app.config["APP_ENV"] == "production":
        raise RuntimeError("Use a production WSGI server in production; Flask's development server is disabled.")
    import os

    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=app.config["APP_ENV"] == "development")

