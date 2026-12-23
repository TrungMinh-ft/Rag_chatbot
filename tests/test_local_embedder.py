import numpy as np
import pytest

from local_embedder import LocalEmbedder, prefixes_for


class FakeModel:
    """Stands in for SentenceTransformer: records inputs, returns unit vectors."""

    def __init__(self, dim: int = 4, max_seq_length: int = 512) -> None:
        self.dim = dim
        self.max_seq_length = max_seq_length
        self.calls: list[dict] = []

    def get_sentence_embedding_dimension(self) -> int:
        return self.dim

    def encode(self, texts, **kwargs):
        self.calls.append({"texts": list(texts), **kwargs})
        out = np.zeros((len(texts), self.dim), dtype=np.float64)
        out[:, 0] = 1.0
        return out


def test_prefixes_for_e5_and_others() -> None:
    assert prefixes_for("intfloat/multilingual-e5-base") == ("query: ", "passage: ")
    assert prefixes_for("BAAI/bge-m3") == ("", "")


def test_dim_mismatch_raises() -> None:
    with pytest.raises(ValueError, match="EMBED_DIM"):
        LocalEmbedder("any/model", dim=768, model=FakeModel(dim=1024))


def test_documents_use_passage_prefix_and_normalize_flag() -> None:
    m = FakeModel()
    emb = LocalEmbedder("intfloat/multilingual-e5-base", dim=4, model=m)
    vecs = emb.embed_documents(["a", "b"])
    assert vecs.shape == (2, 4) and vecs.dtype == np.float32
    assert m.calls[0]["texts"] == ["passage: a", "passage: b"]
    assert m.calls[0]["normalize_embeddings"] is True


def test_query_uses_query_prefix_and_shape() -> None:
    m = FakeModel()
    emb = LocalEmbedder("intfloat/multilingual-e5-base", dim=4, model=m)
    q = emb.embed_query("hello")
    assert q.shape == (4,)
    assert m.calls[0]["texts"] == ["query: hello"]


def test_empty_inputs() -> None:
    emb = LocalEmbedder("BAAI/bge-m3", dim=4, model=FakeModel())
    assert emb.embed_documents([]).shape == (0, 4)
    with pytest.raises(ValueError):
        emb.embed_query("   ")


def test_short_context_model_logs_warning(caplog) -> None:
    with caplog.at_level("WARNING"):
        LocalEmbedder("m", dim=4, model=FakeModel(max_seq_length=128))
    assert "truncated" in caplog.text
