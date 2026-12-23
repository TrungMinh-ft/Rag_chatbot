"""Build the vector index from every supported file under data/raw/.
Xây index vector từ mọi file được hỗ trợ trong data/raw/.

Usage / Cách dùng:
    python ingest.py
    python ingest.py --data-dir data/raw
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from google.genai import errors

from config import Settings
from loader import SUPPORTED_EXTENSIONS, Document, load_document
from rag import RAGPipeline

logger = logging.getLogger("ingest")


def collect_files(data_dir: Path) -> list[Path]:
    """Recursively list supported files in `data_dir`, sorted for determinism.

    Raises:
        FileNotFoundError: If `data_dir` does not exist.
    """
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Data directory not found: {data_dir.resolve()}")
    return sorted(
        p for p in data_dir.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    parser = argparse.ArgumentParser(description="Build the RAG index from data/raw.")
    parser.add_argument("--data-dir", default="data/raw", help="Folder containing .pdf/.txt/.md files")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        settings = Settings.from_env()
    except ValueError as exc:
        logger.error("%s", exc)
        return 2

    data_dir = Path(args.data_dir)
    try:
        files = collect_files(data_dir)
    except FileNotFoundError as exc:
        logger.error("%s", exc)
        return 2
    if not files:
        logger.error("No supported files (%s) in %s", sorted(SUPPORTED_EXTENSIONS), data_dir.resolve())
        return 1

    docs: list[Document] = []
    for path in files:
        label = path.relative_to(data_dir).as_posix()  # distinguishes same-named files in subfolders
        try:
            loaded = load_document(label, path.read_bytes())
        except (ValueError, OSError) as exc:
            logger.warning("Skip %s: %s", label, exc)
            continue
        logger.info("Loaded %s (%d page/section(s))", label, len(loaded))
        docs.extend(loaded)
    if not docs:
        logger.error("No extractable text found in any file.")
        return 1

    pipeline = RAGPipeline(settings)  # empty store => full rebuild
    try:
        n_chunks = pipeline.ingest(docs)
    except errors.APIError as exc:
        logger.error("Embedding failed (%s): %s. Index was NOT saved.", exc.code, exc.message)
        return 3

    pipeline.save()
    logger.info("Done: %d chunks indexed -> %s", n_chunks, Path(settings.index_dir).resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
