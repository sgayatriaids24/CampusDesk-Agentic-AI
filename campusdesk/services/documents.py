"""PDF extraction, chunking, and local lexical retrieval."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class ParsedPDF:
    text: str
    chunks: list[str]
    page_count: int


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    if chunk_size < 1 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Chunk size must be positive and overlap smaller than chunk size.")
    words = text.split()
    step = chunk_size - overlap
    return [" ".join(words[start:start + chunk_size]) for start in range(0, len(words), step)]


def parse_pdf(data: bytes, max_pages: int) -> ParsedPDF:
    reader = PdfReader(BytesIO(data), strict=False)
    if reader.is_encrypted:
        try:
            decrypted = reader.decrypt("")
        except Exception as error:
            raise ValueError("This PDF is encrypted and cannot be opened.") from error
        if not decrypted:
            raise ValueError("This PDF is encrypted and cannot be opened.")
    page_count = len(reader.pages)
    if page_count == 0:
        raise ValueError("This PDF has no pages.")
    if page_count > max_pages:
        raise ValueError(f"This PDF exceeds the {max_pages}-page limit.")
    page_texts = []
    for page in reader.pages:
        try:
            value = page.extract_text(extraction_mode="layout") or ""
        except TypeError:
            value = page.extract_text() or ""
        page_texts.append(value)
    text = "\n".join(page_texts).strip()
    if not text:
        raise ValueError("No selectable text was found in this PDF. Scanned-PDF OCR is not available yet.")
    chunks = chunk_text(text)
    return ParsedPDF(text=text, chunks=chunks, page_count=page_count)


def retrieve_relevant_chunks(question: str, chunks: list[str], top_k: int = 3) -> list[str]:
    if not chunks or not question.strip():
        return []
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        matrix = vectorizer.fit_transform(chunks + [question])
    except ValueError:
        return []
    scores = cosine_similarity(matrix[-1], matrix[:-1])[0]
    selected = scores.argsort()[::-1][:top_k]
    return [chunks[index] for index in selected if scores[index] > 0.02]

