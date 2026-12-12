"""Baseline unit and HTTP smoke tests; no live Gemini credentials are used."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from campusdesk import create_app
from campusdesk.services.documents import chunk_text, retrieve_relevant_chunks
from campusdesk.services.faq import load_faq


class FakeProvider:
    def generate(self, system_instruction, user_message, image=None):
        return f"mock response: {user_message}"


def test_faq_json_is_valid():
    app = create_app("test")
    entries = load_faq(app.config["FAQ_PATH"])
    assert entries
    assert all(item.get("question") and item.get("answer") for item in entries)
    assert app.test_client().get("/").status_code == 200


def test_chunking_covers_all_text():
    text = " ".join(f"word{i}" for i in range(100))
    chunks = chunk_text(text, chunk_size=30, overlap=5)
    assert len(chunks) > 1
    assert chunks[0].startswith("word0")
    assert chunks[-1].endswith("word99")


def test_chunking_handles_short_and_empty_text():
    assert chunk_text("This is a short sentence.") == ["This is a short sentence."]
    assert chunk_text("") == []


def test_chunking_rejects_invalid_settings():
    try:
        chunk_text("words", chunk_size=3, overlap=3)
    except ValueError:
        pass
    else:
        raise AssertionError("overlap must be smaller than chunk size")


def test_retrieval_is_lexical_and_empty_safe():
    chunks = ["library book borrowing rules", "exam timetable and dates"]
    assert retrieve_relevant_chunks("library borrowing", chunks)[0] == chunks[0]
    assert retrieve_relevant_chunks("", chunks) == []
    assert retrieve_relevant_chunks("anything", []) == []


def test_chat_works_with_mock_provider_without_a_key():
    app = create_app("test", {"GEMINI_API_KEY": None})
    app.extensions["ai_provider"] = FakeProvider()
    response = app.test_client().post("/chat", json={"message": "hello"})
    assert response.status_code == 200
    assert response.get_json()["reply"] == "mock response: hello"


def test_disabled_provider_returns_safe_error():
    app = create_app("test", {"GEMINI_API_KEY": None})
    response = app.test_client().post("/chat", json={"message": "hello"})
    assert response.status_code == 503
    body = response.get_json()
    assert body["error"]["code"] == "provider_not_configured"
    assert "GEMINI_API_KEY" in body["error"]["message"]


def test_chat_validates_request_shape_and_length():
    client = create_app("test", {"GEMINI_API_KEY": None}).test_client()
    assert client.post("/chat", data="no json").status_code == 400
    assert client.post("/chat", json={"message": "  "}).status_code == 400
    assert client.post("/chat", json={"message": "x" * 4001}).status_code == 413


def test_attachment_registry_separates_session_keys():
    app = create_app("test", {"GEMINI_API_KEY": None})
    registry = app.extensions["attachments"]
    from campusdesk.services.attachments import DocumentAttachment

    registry.set_document("session-a", DocumentAttachment("a.pdf", "private A", ["private A"], 1))
    assert registry.get_document("session-b") is None
    assert registry.get_document("session-a").text == "private A"


if __name__ == "__main__":
    import inspect

    tests = [value for name, value in globals().items() if name.startswith("test_") and inspect.isfunction(value)]
    for test in tests:
        test()
        print(f"{test.__name__}: PASSED")
    print(f"\nAll {len(tests)} tests passed!")

