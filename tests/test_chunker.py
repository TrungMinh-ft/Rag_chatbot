import pytest

from chunker import split_text


def test_overlap_and_progress() -> None:
    text = "Câu một. " * 200
    chunks = split_text(text, chunk_size=200, overlap=40)
    assert len(chunks) > 1
    assert all(0 < len(c) <= 200 for c in chunks)


def test_invalid_overlap() -> None:
    with pytest.raises(ValueError):
        split_text("abc", chunk_size=10, overlap=10)


def test_empty_text() -> None:
    assert split_text("   ", 100, 10) == []


def test_english_text() -> None:
    text = "This is a sentence. " * 100
    chunks = split_text(text, chunk_size=150, overlap=20)
    assert len(chunks) > 1
    assert all(len(c) <= 150 for c in chunks)
