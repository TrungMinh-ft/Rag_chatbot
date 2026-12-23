"""Text chunking with overlap and soft boundary snapping.
Cắt văn bản thành các chunk có overlap, ưu tiên cắt ở ranh giới câu/từ.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from loader import Document

# Maps a list of texts to an (n, dim) array of embeddings. Injected so this module
# stays free of any API client and can be unit-tested with a fake embedder.
EmbedFn = Callable[[list[str]], np.ndarray]


@dataclass(frozen=True)
class Chunk:
    """A retrievable piece of text with provenance."""

    text: str
    source: str
    page: int | None
    chunk_id: int


def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text into overlapping chunks, preferring sentence/word boundaries.

    Args:
        text: Input text.
        chunk_size: Maximum characters per chunk (> 0).
        overlap: Characters shared between consecutive chunks (0 <= overlap < chunk_size).

    Returns:
        List of non-empty chunk strings.

    Raises:
        ValueError: On invalid size/overlap.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must satisfy 0 <= overlap < chunk_size.")

    text = re.sub(r"\s+", " ", text).strip()
    n = len(text)
    chunks: list[str] = []
    start = 0
    while start < n:
        end = min(start + chunk_size, n)
        if end < n:
            lower = start + chunk_size // 2
            snap = max(text.rfind(". ", lower, end), text.rfind("? ", lower, end), text.rfind("! ", lower, end))
            if snap != -1:
                end = snap + 1
            else:
                space = text.rfind(" ", lower, end)
                if space != -1:
                    end = space
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        start = max(end - overlap, start + 1)  # guarantees forward progress
    return chunks


_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+|\n{2,}")


def split_sentences(text: str) -> list[str]:
    """Split text into sentences, also treating blank lines (paragraphs/headings) as boundaries."""
    parts = (re.sub(r"\s+", " ", p).strip() for p in _SENTENCE_BOUNDARY.split(text))
    return [p for p in parts if p]


def semantic_split_text(
    text: str,
    embed_fn: EmbedFn,
    percentile: float = 90.0,
    min_chars: int = 200,
    max_chars: int = 1000,
) -> list[str]:
    """Split text where the topic changes, detected from embeddings of adjacent sentences.

    Steps: sentences -> embeddings -> cosine distance between neighbours ->
    break wherever the distance exceeds the given percentile -> enforce size limits.

    Args:
        text: Input text.
        embed_fn: Callable mapping texts to an (n, dim) embedding array.
        percentile: In (0, 100). Higher => fewer, larger chunks.
        min_chars: Segments shorter than this are merged into the previous chunk.
        max_chars: Hard upper bound; longer segments are re-split with `split_text`.

    Returns:
        List of non-empty chunk strings.

    Raises:
        ValueError: On invalid parameters or if `embed_fn` returns the wrong shape.
    """
    if not 0.0 < percentile < 100.0:
        raise ValueError("percentile must be in (0, 100).")
    if not 0 <= min_chars < max_chars:
        raise ValueError("min_chars must satisfy 0 <= min_chars < max_chars.")

    sentences = split_sentences(text)
    if not sentences:
        return []

    segments: list[str]
    if len(sentences) < 3:  # too few points for a meaningful distance distribution
        segments = [" ".join(sentences)]
    else:
        vecs = np.asarray(embed_fn(sentences), dtype=np.float32)
        if vecs.ndim != 2 or vecs.shape[0] != len(sentences):
            raise ValueError(f"embed_fn returned shape {vecs.shape} for {len(sentences)} sentences.")
        vecs = vecs / np.clip(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-12, None)
        distances = 1.0 - np.sum(vecs[:-1] * vecs[1:], axis=1)  # distance between sentence i and i+1
        threshold = float(np.percentile(distances, percentile))
        segments, current = [], [sentences[0]]
        for i, dist in enumerate(distances):
            if dist > threshold:
                segments.append(" ".join(current))
                current = []
            current.append(sentences[i + 1])
        segments.append(" ".join(current))

    # Enforce size limits: split oversized segments, merge undersized ones into the previous chunk.
    chunks: list[str] = []
    for seg in segments:
        for piece in split_text(seg, max_chars, 0) if len(seg) > max_chars else [seg]:
            if chunks and (len(piece) < min_chars or len(chunks[-1]) < min_chars) \
                    and len(chunks[-1]) + 1 + len(piece) <= max_chars:
                chunks[-1] = f"{chunks[-1]} {piece}"
            else:
                chunks.append(piece)
    return chunks


def chunk_documents(
    docs: list[Document],
    chunk_size: int,
    overlap: int,
    *,
    embed_fn: EmbedFn | None = None,
    percentile: float = 90.0,
    min_chars: int = 200,
) -> list[Chunk]:
    """Chunk Documents, preserving source and page metadata.

    Uses semantic chunking when `embed_fn` is given (with `chunk_size` as the hard maximum;
    `overlap` is ignored), otherwise fixed-size chunking with overlap.
    """
    chunks: list[Chunk] = []
    for doc in docs:
        if embed_fn is None:
            pieces = split_text(doc.text, chunk_size, overlap)
        else:
            pieces = semantic_split_text(doc.text, embed_fn, percentile, min_chars, chunk_size)
        for piece in pieces:
            chunks.append(Chunk(text=piece, source=doc.source, page=doc.page, chunk_id=len(chunks)))
    return chunks