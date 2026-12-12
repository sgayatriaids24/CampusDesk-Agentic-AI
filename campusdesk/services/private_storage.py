"""Private filesystem helpers for uploaded documents and chat images."""

from __future__ import annotations

import os
import re
from pathlib import Path
from uuid import uuid4

from flask import current_app, session
from flask_login import current_user
from sqlalchemy import select

from campusdesk.extensions import db
from campusdesk.models import ImageAttachment


_SAFE_NAMES = {
    "documents": re.compile(r"^[0-9a-f]{32}\.pdf$"),
    "images": re.compile(r"^[0-9a-f]{32}\.(?:png|jpg|webp)$"),
}


def private_directory(kind: str) -> Path:
    if kind not in _SAFE_NAMES:
        raise ValueError("Unknown private storage category.")
    directory = Path(current_app.config["DOCUMENT_STORAGE_PATH"]) / kind
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    return directory.resolve()


def private_file_path(kind: str, storage_name: str) -> Path:
    pattern = _SAFE_NAMES.get(kind)
    if pattern is None or not pattern.fullmatch(storage_name):
        raise ValueError("Invalid generated storage name.")
    directory = private_directory(kind)
    path = (directory / storage_name).resolve()
    if path.parent != directory:
        raise ValueError("Storage path is outside its private directory.")
    return path


def write_private_file(kind: str, extension: str, data: bytes) -> str:
    storage_name = f"{uuid4().hex}.{extension}"
    destination = private_file_path(kind, storage_name)
    temporary = destination.with_name(f".{uuid4().hex}.tmp")
    try:
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        os.replace(temporary, destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        destination.unlink(missing_ok=True)
        raise
    return storage_name


def remove_private_file(kind: str, storage_name: str) -> None:
    try:
        private_file_path(kind, storage_name).unlink(missing_ok=True)
    except (OSError, ValueError):
        current_app.logger.warning("Private attachment cleanup failed")


def delete_image_record(record: ImageAttachment, *, clear_session_pointer: bool = False) -> None:
    storage_name = record.storage_name
    record_id = record.id
    db.session.delete(record)
    db.session.commit()
    remove_private_file("images", storage_name)
    if clear_session_pointer and session.get("pending_image_id") == record_id:
        session.pop("pending_image_id", None)


def clear_pending_image() -> None:
    record_id = session.get("pending_image_id")
    if not record_id or not current_user.is_authenticated:
        session.pop("pending_image_id", None)
        return
    record = db.session.scalar(
        select(ImageAttachment).where(
            ImageAttachment.id == record_id,
            ImageAttachment.owner_id == current_user.get_id(),
        )
    )
    if record is not None:
        delete_image_record(record, clear_session_pointer=True)
    else:
        session.pop("pending_image_id", None)
