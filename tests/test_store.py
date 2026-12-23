import numpy as np
import pytest

from chunker import Chunk
from store import VectorStore


def _unit(v: list[float]) -> np.ndarray:
    a = np.asarray(v, dtype=np.float32)
    return a / np.linalg.norm(a)


def _make_store() -> VectorStore:
    store = VectorStore(dim=3)
    vectors = np.vstack([_unit([1, 0, 0]), _unit([0, 1, 0]), _unit([1, 1, 0])])
    chunks = [Chunk(text=t, source="s.txt", page=None, chunk_id=i) for i, t in enumerate(["a", "b", "ab"])]
    store.add(vectors, chunks)
    return store


def test_search_orders_by_score() -> None:
    hits = _make_store().search(_unit([1, 0, 0]), k=2)
    assert [c.text for c, _ in hits] == ["a", "ab"]
    assert hits[0][1] == pytest.approx(1.0, abs=1e-5)


def test_save_and_load_roundtrip(tmp_path) -> None:
    store = _make_store()
    store.save(tmp_path)
    loaded = VectorStore.load(tmp_path, dim=3)
    assert len(loaded) == 3
    assert loaded.search(_unit([0, 1, 0]), k=1)[0][0].text == "b"


def test_load_dim_mismatch(tmp_path) -> None:
    _make_store().save(tmp_path)
    with pytest.raises(ValueError):
        VectorStore.load(tmp_path, dim=4)


def test_add_shape_mismatch() -> None:
    store = VectorStore(dim=3)
    with pytest.raises(ValueError):
        store.add(np.zeros((1, 5), dtype=np.float32), [Chunk("x", "s", None, 0)])
