"""Central configuration for the RAG chatbot.
Cấu hình trung tâm cho RAG chatbot.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

# API key lookup order (first non-empty wins) / Thứ tự tìm API key (biến đầu tiên có giá trị sẽ được dùng)
_KEY_ENV_NAMES = ("GOOGLE_GENERATIVE_AI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")


@dataclass(frozen=True)
class Settings:
    """Immutable application settings.

    Attributes:
        api_key: Gemini API key from Google AI Studio.
        embed_model: Embedding model name.
        chat_model: Generation model name (verify the free-tier model in AI Studio).
        embed_dim: Output dimensionality for embeddings (<= 3072).
        chunk_size: Max characters per chunk.
        chunk_overlap: Overlapping characters between consecutive chunks (fixed strategy only).
        embed_backend: "gemini" (API) or "local" (sentence-transformers on this machine).
        local_embed_model: Hugging Face model id used when embed_backend="local".
        chunk_strategy: "fixed" (character window + overlap) or "semantic" (embedding-based).
        semantic_percentile: Semantic strategy: break where adjacent-sentence distance exceeds
            this percentile (higher => fewer, larger chunks).
        semantic_min_chars: Semantic strategy: pieces shorter than this are merged into the previous chunk.
        top_k: Number of chunks retrieved per query.
        min_score: Minimum cosine similarity for a chunk to be used as context.
        embed_batch_size: Number of texts per embedding request.
        max_retries: Max retries on transient API errors.
        index_dir: Directory where the vector index is persisted.
        seed: Random seed (kept for reproducibility of any stochastic extension).
    """

    api_key: str
    embed_model: str = "gemini-embedding-001"
    chat_model: str = "gemini-3.5-flash"  # placeholder default; override via GEMINI_CHAT_MODEL
    embed_dim: int = 768
    embed_backend: str = "gemini"
    local_embed_model: str = "intfloat/multilingual-e5-base"
    chunk_size: int = 1000
    chunk_overlap: int = 150
    chunk_strategy: str = "semantic"
    semantic_percentile: float = 90.0
    semantic_min_chars: int = 200
    top_k: int = 4
    min_score: float = 0.35
    embed_batch_size: int = 50
    max_retries: int = 5
    index_dir: str = "./index"
    seed: int = 42

    @classmethod
    def from_env(cls) -> "Settings":
        """Build settings from environment variables.

        API key lookup order (first non-empty wins):
            1. GOOGLE_GENERATIVE_AI_API_KEY  (set by `use-gemini-main/backup` in $PROFILE)
            2. GEMINI_API_KEY
            3. GOOGLE_API_KEY

        Optional overrides: GEMINI_CHAT_MODEL, EMBED_DIM, TOP_K, MIN_SCORE,
        CHUNK_STRATEGY ("fixed" | "semantic"), SEMANTIC_PERCENTILE,
        EMBED_BACKEND ("gemini" | "local"), LOCAL_EMBED_MODEL.

        Raises:
            ValueError: If no API key is found or a numeric variable is malformed.
        """
        api_key = next(
            (os.environ[name] for name in _KEY_ENV_NAMES if os.environ.get(name)),
            None,
        )
        if not api_key:
            raise ValueError(
                "No API key found. In PowerShell run `use-gemini-main` (or `use-gemini-backup`) first. "
                "/ Chưa có API key. Hãy chạy `use-gemini-main` (hoặc `use-gemini-backup`) trước."
            )
        strategy = os.environ.get("CHUNK_STRATEGY", cls.chunk_strategy).strip().lower()
        if strategy not in {"fixed", "semantic"}:
            raise ValueError(f"CHUNK_STRATEGY must be 'fixed' or 'semantic', got '{strategy}'.")
        backend = os.environ.get("EMBED_BACKEND", cls.embed_backend).strip().lower()
        if backend not in {"gemini", "local"}:
            raise ValueError(f"EMBED_BACKEND must be 'gemini' or 'local', got '{backend}'.")
        try:
            return cls(
                api_key=api_key,
                embed_backend=backend,
                local_embed_model=os.environ.get("LOCAL_EMBED_MODEL", cls.local_embed_model),
                chunk_strategy=strategy,
                semantic_percentile=float(os.environ.get("SEMANTIC_PERCENTILE", cls.semantic_percentile)),
                chat_model=os.environ.get("GEMINI_CHAT_MODEL", cls.chat_model),
                embed_dim=int(os.environ.get("EMBED_DIM", cls.embed_dim)),
                top_k=int(os.environ.get("TOP_K", cls.top_k)),
                min_score=float(os.environ.get("MIN_SCORE", cls.min_score)),
            )
        except ValueError as exc:
            raise ValueError(f"Invalid numeric environment variable: {exc}") from exc
