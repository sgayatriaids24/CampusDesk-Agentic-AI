"""Per-session temporary attachment registry; replaced by owned persistence in Stage 3."""

from __future__ import annotations

from dataclasses import dataclass
from threading import RLock


@dataclass
class DocumentAttachment:
    filename: str
    text: str
    chunks: list[str]
    page_count: int


class AttachmentRegistry:
    """App-scoped memory keyed by an unguessable signed-session identifier."""

    def __init__(self):
        self._documents: dict[str, DocumentAttachment] = {}
        self._images: dict[str, tuple[str, bytes, str]] = {}
        self._lock = RLock()

    def set_document(self, key: str, document: DocumentAttachment) -> None:
        with self._lock:
            self._documents[key] = document

    def get_document(self, key: str) -> DocumentAttachment | None:
        with self._lock:
            return self._documents.get(key)

    def set_image(self, key: str, name: str, data: bytes, mime_type: str) -> None:
        with self._lock:
            self._images[key] = (name, data, mime_type)

    def get_image(self, key: str):
        with self._lock:
            return self._images.get(key)

    def clear(self, key: str) -> None:
        with self._lock:
            self._documents.pop(key, None)
            self._images.pop(key, None)

