"""Document loading: PDF, TXT, Markdown.
Nạp tài liệu: PDF, TXT, Markdown.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


@dataclass(frozen=True)
class Document:
    """A unit of raw text with provenance metadata."""

    text: str
    source: str
    page: int | None = None


def load_document(name: str, data: bytes) -> list[Document]:
    """Parse raw bytes of a file into a list of Documents.

    Args:
        name: File name (used to infer the format and as the `source` label).
        data: Raw file content.

    Returns:
        One Document per PDF page, or a single Document for text files.

    Raises:
        ValueError: If the extension is unsupported or the file cannot be parsed.
    """
    ext = Path(name).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Supported: {sorted(SUPPORTED_EXTENSIONS)}")

    if ext == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(data))
            docs = [
                Document(text=(page.extract_text() or ""), source=name, page=i + 1)
                for i, page in enumerate(reader.pages)
            ]
        except (PdfReadError, ValueError, OSError) as exc:
            raise ValueError(f"Cannot parse PDF '{name}': {exc}") from exc
        docs = [d for d in docs if d.text.strip()]
        if not docs:
            logger.warning("No extractable text in '%s' (scanned PDF? OCR is required).", name)
        return docs

    try:
        text = data.decode("utf-8-sig")  # utf-8-sig also strips a Windows BOM
    except UnicodeDecodeError as exc:
        raise ValueError(f"File '{name}' is not valid UTF-8 text.") from exc
    return [Document(text=text, source=name)] if text.strip() else []


def load_path(path: str | Path) -> list[Document]:
    """Convenience wrapper that reads a file from disk."""
    p = Path(path)
    try:
        return load_document(p.name, p.read_bytes())
    except FileNotFoundError as exc:
        raise ValueError(f"File not found: {p}") from exc
