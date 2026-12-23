import pytest

from config import Settings

_KEYS = ("GOOGLE_GENERATIVE_AI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")


def _clear(monkeypatch) -> None:
    for k in (*_KEYS, "GEMINI_CHAT_MODEL", "EMBED_DIM", "TOP_K", "MIN_SCORE"):
        monkeypatch.delenv(k, raising=False)


def test_missing_key(monkeypatch) -> None:
    _clear(monkeypatch)
    with pytest.raises(ValueError):
        Settings.from_env()


def test_profile_variable_has_priority(monkeypatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "other")
    monkeypatch.setenv("GOOGLE_GENERATIVE_AI_API_KEY", "from-profile")
    assert Settings.from_env().api_key == "from-profile"


def test_overrides(monkeypatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("TOP_K", "7")
    monkeypatch.setenv("MIN_SCORE", "0.5")
    monkeypatch.setenv("GEMINI_CHAT_MODEL", "my-model")
    s = Settings.from_env()
    assert (s.top_k, s.min_score, s.chat_model) == (7, 0.5, "my-model")


def test_bad_number(monkeypatch) -> None:
    _clear(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("TOP_K", "abc")
    with pytest.raises(ValueError):
        Settings.from_env()


def test_chunk_strategy_default_and_override(monkeypatch) -> None:
    _clear(monkeypatch)
    monkeypatch.delenv("CHUNK_STRATEGY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    assert Settings.from_env().chunk_strategy == "semantic"
    monkeypatch.setenv("CHUNK_STRATEGY", "FIXED")
    assert Settings.from_env().chunk_strategy == "fixed"
    monkeypatch.setenv("CHUNK_STRATEGY", "weird")
    with pytest.raises(ValueError):
        Settings.from_env()


def test_embed_backend_default_and_override(monkeypatch) -> None:
    _clear(monkeypatch)
    for k in ("EMBED_BACKEND", "LOCAL_EMBED_MODEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    s = Settings.from_env()
    assert (s.embed_backend, s.local_embed_model) == ("gemini", "intfloat/multilingual-e5-base")
    monkeypatch.setenv("EMBED_BACKEND", "LOCAL")
    monkeypatch.setenv("LOCAL_EMBED_MODEL", "BAAI/bge-m3")
    s = Settings.from_env()
    assert (s.embed_backend, s.local_embed_model) == ("local", "BAAI/bge-m3")
    monkeypatch.setenv("EMBED_BACKEND", "cloud")
    with pytest.raises(ValueError):
        Settings.from_env()
