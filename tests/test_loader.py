import pytest

from loader import load_document


def test_load_txt_vietnamese() -> None:
    docs = load_document("a.txt", "Xin chào thế giới".encode("utf-8"))
    assert len(docs) == 1 and docs[0].source == "a.txt" and docs[0].page is None


def test_load_markdown_with_bom() -> None:
    docs = load_document("a.md", b"\xef\xbb\xbf# Title\nBody")
    assert docs[0].text.startswith("# Title")


def test_empty_text_returns_nothing() -> None:
    assert load_document("a.txt", b"   \n") == []


def test_unsupported_extension() -> None:
    with pytest.raises(ValueError):
        load_document("a.docx", b"x")


def test_invalid_utf8() -> None:
    with pytest.raises(ValueError):
        load_document("a.txt", b"\xff\xfe\x00bad")
