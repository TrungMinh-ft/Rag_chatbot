import numpy as np
import pytest

from chunker import chunk_documents, semantic_split_text, split_sentences
from loader import Document

_TOPICS = {"mèo": 0, "xe": 1, "bánh": 2}


def fake_embed(texts: list[str]) -> np.ndarray:
    """Deterministic embedder: one axis per topic keyword, plus a tiny per-text offset."""
    out = np.full((len(texts), 4), 0.01, dtype=np.float32)
    for i, t in enumerate(texts):
        for kw, axis in _TOPICS.items():
            if kw in t:
                out[i, axis] = 1.0
        out[i, 3] += 0.001 * (i % 3)
    return out


def _doc_text() -> str:
    cat = " ".join(f"Con mèo số {i} rất dễ thương." for i in range(4))
    car = " ".join(f"Chiếc xe số {i} chạy khá nhanh." for i in range(4))
    cake = " ".join(f"Chiếc bánh số {i} có vị ngọt." for i in range(4))
    return f"{cat} {car} {cake}"


def test_split_sentences_handles_paragraphs() -> None:
    assert split_sentences("Một câu. Hai câu?\n\n# Tiêu đề\n\nBa câu!") == ["Một câu.", "Hai câu?", "# Tiêu đề", "Ba câu!"]


def test_breaks_at_topic_changes() -> None:
    chunks = semantic_split_text(_doc_text(), fake_embed, percentile=80, min_chars=0, max_chars=1000)
    assert len(chunks) == 3
    assert "mèo" in chunks[0] and "xe" not in chunks[0]
    assert "xe" in chunks[1] and "bánh" in chunks[2]


def test_max_chars_is_enforced() -> None:
    chunks = semantic_split_text(_doc_text(), fake_embed, percentile=99, min_chars=0, max_chars=120)
    assert chunks and all(len(c) <= 120 for c in chunks)


def test_min_chars_merges_small_pieces() -> None:
    chunks = semantic_split_text(_doc_text(), fake_embed, percentile=80, min_chars=10_000 - 1, max_chars=10_000)
    assert len(chunks) == 1


def test_empty_and_short_text() -> None:
    assert semantic_split_text("   ", fake_embed) == []
    assert semantic_split_text("Chỉ một câu mèo.", fake_embed) == ["Chỉ một câu mèo."]


def test_bad_embed_shape_raises() -> None:
    with pytest.raises(ValueError):
        semantic_split_text(_doc_text(), lambda t: np.zeros((1, 4)), percentile=80)


def test_invalid_params() -> None:
    with pytest.raises(ValueError):
        semantic_split_text("a. b. c.", fake_embed, percentile=100)
    with pytest.raises(ValueError):
        semantic_split_text("a. b. c.", fake_embed, min_chars=50, max_chars=50)


def test_chunk_documents_semantic_keeps_metadata_and_fixed_is_default() -> None:
    docs = [Document(text=_doc_text(), source="s.txt", page=3)]
    sem = chunk_documents(docs, 1000, 150, embed_fn=fake_embed, percentile=80, min_chars=0)
    assert all(c.source == "s.txt" and c.page == 3 for c in sem) and len(sem) == 3
    fixed = chunk_documents(docs, 200, 20)
    assert len(fixed) > 1
