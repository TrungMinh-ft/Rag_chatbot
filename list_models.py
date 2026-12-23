"""Verify the API key works and list models usable for generation/embedding.
Kiểm tra API key hoạt động và liệt kê model dùng được cho generation/embedding.

Usage / Cách dùng:
    python list_models.py
Note: this lists what the API exposes; it does NOT tell you which models are
inside your free tier. Check limits in Google AI Studio, then try a model.
Lưu ý: script chỉ liệt kê model mà API cung cấp, KHÔNG cho biết model nào nằm trong
free tier. Hãy xem giới hạn trong Google AI Studio rồi thử từng model.
"""
from __future__ import annotations

import sys

from google import genai
from google.genai import errors

from config import Settings


def main() -> int:
    """CLI entry point. Returns a process exit code."""
    try:
        settings = Settings.from_env()
    except ValueError as exc:
        print(f"[Config error] {exc}")
        return 2

    client = genai.Client(api_key=settings.api_key)
    try:
        for model in client.models.list():
            actions = list(getattr(model, "supported_actions", None) or [])
            if "generateContent" in actions or "embedContent" in actions:
                print(f"{model.name}\t{','.join(actions)}")
    except errors.APIError as exc:
        print(f"[API error {exc.code}] {exc.message}  (invalid key or no access?)")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
