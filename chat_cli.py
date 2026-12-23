"""Interactive terminal chat over the persisted index.
Chat trên terminal dựa trên index đã tạo.

Usage / Cách dùng:
    python chat_cli.py
Type 'exit' or press Ctrl+C to quit. / Gõ 'exit' hoặc nhấn Ctrl+C để thoát.
"""
from __future__ import annotations

import sys

from google.genai import errors

from config import Settings
from rag import RAGPipeline


def main() -> int:
    """CLI entry point. Returns a process exit code."""
    try:
        settings = Settings.from_env()
        pipeline = RAGPipeline.load(settings)
    except ValueError as exc:  # missing key or index dimension mismatch
        print(f"[Config error] {exc}")
        return 2

    if pipeline.num_chunks == 0:
        print("Index is empty. Put files into data/raw/ and run: python ingest.py")
        print("Index đang trống. Hãy bỏ file vào data/raw/ rồi chạy: python ingest.py")
        return 1

    print(f"Loaded index: {pipeline.num_chunks} chunks | chat model: {settings.chat_model}")
    print("Ask a question in English or Vietnamese (type 'exit' to quit).")
    print("Hãy hỏi bằng tiếng Việt hoặc tiếng Anh (gõ 'exit' để thoát).")

    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question.lower() in {"exit", "quit", ":q"}:
            break
        if not question:
            continue
        try:
            answer = pipeline.ask(question)
        except errors.APIError as exc:
            print(f"[API error {exc.code}] {exc.message}\n(429 = rate limit; wait a minute and retry.)")
            continue
        print(f"\nBot: {answer.text}")
        for i, (chunk, score) in enumerate(answer.sources, start=1):
            page = f", p.{chunk.page}" if chunk.page else ""
            print(f"  [{i}] {chunk.source}{page}  (score={score:.2f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
