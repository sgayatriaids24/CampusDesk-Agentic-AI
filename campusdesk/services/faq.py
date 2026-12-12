"""FAQ loading and prompt formatting."""

from __future__ import annotations

import json
from pathlib import Path


def load_faq(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, list) or any(not isinstance(item, dict) or not item.get("question") or not item.get("answer") for item in data):
        raise ValueError("FAQ data must be a list of question and answer entries.")
    return data


def faq_context(entries: list[dict[str, str]]) -> str:
    return "\n\n".join(f"Q: {item['question']}\nA: {item['answer']}" for item in entries)

