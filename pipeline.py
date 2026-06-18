"""Shared document processing logic for local and Modal evaluation runs."""

from __future__ import annotations

import json
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_CHUNK_SIZE = 900
DEFAULT_SIMULATED_DELAY_SECONDS = 0.15
STOPWORDS = {
    "about",
    "after",
    "also",
    "among",
    "because",
    "been",
    "being",
    "could",
    "document",
    "each",
    "from",
    "have",
    "into",
    "more",
    "should",
    "than",
    "that",
    "their",
    "there",
    "these",
    "this",
    "through",
    "using",
    "were",
    "which",
    "while",
    "with",
    "would",
}


def utc_now() -> str:
    """Return a stable timestamp format for saved experiment records."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_document_text(input_path: str | Path) -> str:
    """Load UTF-8 text or extract text from a small PDF file."""
    path = Path(input_path)
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError(
                "PDF input needs pypdf. For local PDF testing, run: "
                "python -m pip install -r requirements-local.txt"
            ) from exc
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    raise ValueError("Input must be a .txt, .md, or .pdf file.")


def split_text(text: str, max_chars: int = DEFAULT_CHUNK_SIZE) -> list[str]:
    """Split normalized text into approximately sized, word-safe chunks."""
    if max_chars < 100:
        raise ValueError("chunk_size must be at least 100 characters.")
    words = re.sub(r"\s+", " ", text).strip().split(" ")
    words = [word for word in words if word]
    if not words:
        return []

    chunks: list[str] = []
    current: list[str] = []
    current_length = 0
    for word in words:
        additional = len(word) + (1 if current else 0)
        if current and current_length + additional > max_chars:
            chunks.append(" ".join(current))
            current = [word]
            current_length = len(word)
        else:
            current.append(word)
            current_length += additional
    if current:
        chunks.append(" ".join(current))
    return chunks


def make_tasks(
    chunks: list[str], simulated_delay_seconds: float = DEFAULT_SIMULATED_DELAY_SECONDS
) -> list[dict[str, Any]]:
    """Create serializable work items usable locally or by Modal workers."""
    if simulated_delay_seconds < 0:
        raise ValueError("simulated_delay_seconds cannot be negative.")
    return [
        {
            "chunk_index": index,
            "text": chunk,
            "simulated_delay_seconds": simulated_delay_seconds,
        }
        for index, chunk in enumerate(chunks)
    ]


def process_chunk(task: dict[str, Any]) -> dict[str, Any]:
    """Produce a deterministic mock summary for one chunk.

    A small optional sleep simulates model inference so parallel execution can
    be observed without requiring an API key or paid model call.
    """
    started = time.perf_counter()
    text = str(task["text"])
    delay = float(task.get("simulated_delay_seconds", 0.0))
    if delay:
        time.sleep(delay)

    words = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
    keyword_candidates = [
        word.lower()
        for word in words
        if len(word) > 3 and word.lower() not in STOPWORDS
    ]
    top_keywords = [
        {"term": term, "count": count}
        for term, count in Counter(keyword_candidates).most_common(5)
    ]
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", text)
        if sentence.strip()
    ]
    summary = " ".join(sentences[:2]) if sentences else text

    return {
        "chunk_index": int(task["chunk_index"]),
        "character_count": len(text),
        "word_count": len(words),
        "sentence_count": len(sentences),
        "mock_summary": summary[:300],
        "top_keywords": top_keywords,
        "worker_processing_seconds": round(time.perf_counter() - started, 4),
    }


def build_report(
    *,
    input_name: str,
    text: str,
    chunks: list[str],
    chunk_results: list[dict[str, Any]],
    execution_mode: str,
    processing_seconds: float,
) -> dict[str, Any]:
    """Combine chunk results into the output JSON report."""
    ordered_results = sorted(chunk_results, key=lambda result: result["chunk_index"])
    keyword_counts: Counter[str] = Counter()
    for result in ordered_results:
        keyword_counts.update(
            {keyword["term"]: keyword["count"] for keyword in result["top_keywords"]}
        )
    return {
        "generated_at_utc": utc_now(),
        "input": {
            "name": input_name,
            "character_count": len(text),
            "chunk_count": len(chunks),
        },
        "execution_mode": execution_mode,
        "summary": {
            "total_words": sum(result["word_count"] for result in ordered_results),
            "top_keywords": [
                {"term": term, "count": count}
                for term, count in keyword_counts.most_common(10)
            ],
            "chunk_summaries": [
                result["mock_summary"] for result in ordered_results
            ],
        },
        "chunks": ordered_results,
        "processing_seconds": round(processing_seconds, 4),
    }


def write_json(path: str | Path, value: dict[str, Any]) -> None:
    """Create parent directories and write an indented JSON artifact."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
