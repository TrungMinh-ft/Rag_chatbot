"""Gemini embedding client with batching, retry and L2 normalization.
Client embedding Gemini: chia batch, retry khi lỗi tạm thời, chuẩn hóa L2.
"""
from __future__ import annotations

import logging
import random
import time

import numpy as np
from google import genai
from google.genai import errors, types

logger = logging.getLogger(__name__)

_RETRYABLE_CODES = {429, 500, 502, 503, 504}


class GeminiEmbedder:
    """Wraps `client.models.embed_content` with robust batching.

    Args:
        client: An initialized `genai.Client`.
        model: Embedding model name.
        dim: Output dimensionality.
        batch_size: Texts per request.
        max_retries: Retries for transient errors (rate limit, server errors).
    """

    def __init__(
        self,
        client: genai.Client,
        model: str = "gemini-embedding-001",
        dim: int = 768,
        batch_size: int = 50,
        max_retries: int = 5,
    ) -> None:
        self._client = client
        self._model = model
        self._dim = dim
        self._batch_size = batch_size
        self._max_retries = max_retries

    def _embed_batch(self, texts: list[str], task_type: str) -> np.ndarray:
        """Embed one batch with exponential backoff on transient errors."""
        config = types.EmbedContentConfig(task_type=task_type, output_dimensionality=self._dim)
        for attempt in range(self._max_retries + 1):
            try:
                resp = self._client.models.embed_content(model=self._model, contents=texts, config=config)
                vectors = [e.values for e in (resp.embeddings or [])]
                if len(vectors) != len(texts):
                    raise RuntimeError(f"Expected {len(texts)} embeddings, got {len(vectors)}.")
                return np.asarray(vectors, dtype=np.float32)
            except errors.APIError as exc:
                if exc.code not in _RETRYABLE_CODES or attempt == self._max_retries:
                    raise
                delay = min(60.0, 4.0 * (2**attempt)) + random.uniform(0, 1)
                logger.warning("API error %s; retry %d/%d in %.1fs", exc.code, attempt + 1, self._max_retries, delay)
                time.sleep(delay)
        raise RuntimeError("Unreachable: retry loop exited without result.")  # pragma: no cover

    @staticmethod
    def _normalize(mat: np.ndarray) -> np.ndarray:
        """L2-normalize rows (required when dim < 3072, harmless otherwise)."""
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        return mat / np.clip(norms, 1e-12, None)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        """Embed corpus chunks. Returns array of shape (len(texts), dim)."""
        if not texts:
            return np.empty((0, self._dim), dtype=np.float32)
        parts: list[np.ndarray] = []
        for i in range(0, len(texts), self._batch_size):
            batch = texts[i : i + self._batch_size]
            parts.append(self._embed_batch(batch, "RETRIEVAL_DOCUMENT"))
            logger.info("Embedded %d/%d chunks", min(i + self._batch_size, len(texts)), len(texts))
        return self._normalize(np.vstack(parts))

    def embed_query(self, text: str) -> np.ndarray:
        """Embed a single query. Returns array of shape (dim,)."""
        if not text.strip():
            raise ValueError("Query must not be empty.")
        return self._normalize(self._embed_batch([text], "RETRIEVAL_QUERY"))[0]
