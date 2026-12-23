"""Local embedding backend (sentence-transformers) with the same interface as GeminiEmbedder.
Backend embedding chạy local (sentence-transformers), cùng interface với GeminiEmbedder.
"""
from __future__ import annotations

import logging
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

_MIN_RECOMMENDED_SEQ_LEN = 256  # ~1000-char chunks can exceed shorter limits and get silently truncated


def prefixes_for(model_name: str) -> tuple[str, str]:
    """Return (query_prefix, passage_prefix) required by the model family.

    E5 models were trained with "query: " / "passage: " prefixes; most other
    models (e.g. bge-m3, MiniLM) need none. Verify on the model card.
    """
    if "e5" in model_name.lower():
        return "query: ", "passage: "
    return "", ""


class LocalEmbedder:
    """Embeds text on the local CPU/GPU with a sentence-transformers model.

    Args:
        model_name: Hugging Face model id (downloaded once, then cached on disk).
        dim: Expected embedding size; must equal the model's real size.
        batch_size: Texts per forward pass.
        device: "cpu", "cuda", ... or None to let sentence-transformers choose.
        model: Optional pre-built model object (dependency injection, used by tests).

    Raises:
        ImportError: If sentence-transformers is not installed and no model is injected.
        ValueError: If `dim` differs from the model's embedding size.
    """

    def __init__(
        self,
        model_name: str = "intfloat/multilingual-e5-base",
        dim: int = 768,
        batch_size: int = 32,
        device: str | None = None,
        model: Any | None = None,
    ) -> None:
        if model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise ImportError("Local embeddings need: pip install sentence-transformers") from exc
            model = SentenceTransformer(model_name, device=device)
        actual = int(model.get_sentence_embedding_dimension())
        if actual != dim:
            raise ValueError(
                f"Model '{model_name}' produces {actual}-dim vectors but EMBED_DIM={dim}. "
                f"Set EMBED_DIM={actual} and re-run ingest.py."
            )
        max_len = getattr(model, "max_seq_length", None)
        if isinstance(max_len, int) and max_len < _MIN_RECOMMENDED_SEQ_LEN:
            logger.warning(
                "Model max_seq_length=%d tokens: chunks longer than this are silently truncated.", max_len
            )
        self._model = model
        self._dim = dim
        self._batch_size = batch_size
        self._query_prefix, self._passage_prefix = prefixes_for(model_name)

    def _encode(self, texts: list[str], prefix: str) -> np.ndarray:
        vecs = self._model.encode(
            [prefix + t for t in texts],
            batch_size=self._batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vecs, dtype=np.float32)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        """Embed corpus chunks. Returns array of shape (len(texts), dim)."""
        if not texts:
            return np.empty((0, self._dim), dtype=np.float32)
        out = self._encode(texts, self._passage_prefix)
        logger.info("Embedded %d texts locally", len(texts))
        return out

    def embed_query(self, text: str) -> np.ndarray:
        """Embed a single query. Returns array of shape (dim,)."""
        if not text.strip():
            raise ValueError("Query must not be empty.")
        return self._encode([text], self._query_prefix)[0]
