"""Run the document pipeline sequentially on the local machine."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from pipeline import (
    DEFAULT_CHUNK_SIZE,
    DEFAULT_SIMULATED_DELAY_SECONDS,
    build_report,
    load_document_text,
    make_tasks,
    process_chunk,
    split_text,
    utc_now,
    write_json,
)


PROJECT_DIR = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Run local sequential document processing.")
    parser.add_argument(
        "--input-path", default=str(PROJECT_DIR / "sample_input.txt"), help="Text or PDF input."
    )
    parser.add_argument(
        "--output-path",
        default=str(PROJECT_DIR / "results" / "output.json"),
        help="JSON report path.",
    )
    parser.add_argument(
        "--metrics-path",
        default=str(PROJECT_DIR / "results" / "metrics.json"),
        help="Timing metrics path.",
    )
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument(
        "--simulated-delay-seconds",
        type=float,
        default=DEFAULT_SIMULATED_DELAY_SECONDS,
        help="Mock per-chunk processing delay; use 0 for raw CPU-only timing.",
    )
    args = parser.parse_args()

    run_started = time.perf_counter()
    preparation_started = time.perf_counter()
    text = load_document_text(args.input_path)
    chunks = split_text(text, args.chunk_size)
    tasks = make_tasks(chunks, args.simulated_delay_seconds)
    preparation_seconds = time.perf_counter() - preparation_started

    processing_started = time.perf_counter()
    chunk_results = [process_chunk(task) for task in tasks]
    processing_seconds = time.perf_counter() - processing_started
    report = build_report(
        input_name=Path(args.input_path).name,
        text=text,
        chunks=chunks,
        chunk_results=chunk_results,
        execution_mode="local_sequential",
        processing_seconds=processing_seconds,
    )
    write_json(args.output_path, report)
    if Path(args.output_path).name == "output.json":
        write_json(Path(args.output_path).with_name("local_output.json"), report)

    metrics = {
        "recorded_at_utc": utc_now(),
        "run_type": "local_sequential",
        "input_path": str(Path(args.input_path).resolve()),
        "chunk_count": len(chunks),
        "chunk_size": args.chunk_size,
        "simulated_delay_seconds_per_chunk": args.simulated_delay_seconds,
        "input_and_chunking_seconds": round(preparation_seconds, 4),
        "local_sequential_processing_seconds": round(processing_seconds, 4),
        "end_to_end_seconds": round(time.perf_counter() - run_started, 4),
        "output_path": str(Path(args.output_path).resolve()),
    }
    write_json(args.metrics_path, metrics)
    if Path(args.metrics_path).name == "metrics.json":
        write_json(Path(args.metrics_path).with_name("local_metrics.json"), metrics)

    print("Local baseline complete.")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
