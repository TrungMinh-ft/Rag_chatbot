"""A minimal persistent vector store (brute-force cosine similarity).
Vector store tối giản, lưu ra đĩa, tìm bằng cosine brute-force.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from chunker import Chunk


class VectorStore:
    """In-memory vector store with disk persistence.

    Vectors are assumed L2-normalized, so cosine similarity == dot product.
    Brute-force search is adequate up to roughly 10^5 chunks; beyond that,
    switch to FAISS/Chroma (see docs).
    """

    def __init__(self, dim: int) -> None:
        self._dim = dim
        self._vectors = np.empty((0, dim), dtype=np.float32)
        self._chunks: list[Chunk] = []

    def __len__(self) -> int:
        return len(self._chunks)

    def add(self, vectors: np.ndarray, chunks: list[Chunk]) -> None:
        """Append vectors and their chunks.

        Raises:
            ValueError: On shape mismatch.
        """
        if vectors.ndim != 2 or vectors.shape[1] != self._dim:
            raise ValueError(f"Expected vectors of shape (n, {self._dim}), got {vectors.shape}.")
        if vectors.shape[0] != len(chunks):
            raise ValueError("Number of vectors and chunks must match.")
        self._vectors = np.vstack([self._vectors, vectors.astype(np.float32)])
        self._chunks.extend(chunks)

    def search(self, query: np.ndarray, k: int) -> list[tuple[Chunk, float]]:
        """Return the top-k (chunk, cosine_score) pairs, best first."""
        if len(self) == 0:
            return []
        if query.shape != (self._dim,):
            raise ValueError(f"Expected query of shape ({self._dim},), got {query.shape}.")
        scores = self._vectors @ query
        k = min(k, len(self))
        top = np.argpartition(-scores, k - 1)[:k]
        top = top[np.argsort(-scores[top])]
        return [(self._chunks[i], float(scores[i])) for i in top]

    def save(self, directory: str | Path) -> None:
        """Persist the index to `directory` (vectors.npy + chunks.json)."""
        d = Path(directory)
        d.mkdir(parents=True, exist_ok=True)
        np.save(d / "vectors.npy", self._vectors)
        (d / "chunks.json").write_text(
            json.dumps([asdict(c) for c in self._chunks], ensure_ascii=False), encoding="utf-8"
        )

    @classmethod
    def load(cls, directory: str | Path, dim: int) -> "VectorStore":
        """Load a persisted index.

        Raises:
            FileNotFoundError: If the index files are missing.
            ValueError: If the stored dimensionality differs from `dim`
                (happens when you change the embedding model or `embed_dim`).
        """
        d = Path(directory)
        vectors = np.load(d / "vectors.npy")
        chunks = [Chunk(**c) for c in json.loads((d / "chunks.json").read_text(encoding="utf-8"))]
        if vectors.shape[1] != dim:
            raise ValueError(f"Index dim {vectors.shape[1]} != configured dim {dim}. Re-index required.")
        store = cls(dim)
        store.add(vectors, chunks)
        return store
