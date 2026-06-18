"""Modal implementation of the document-processing evaluation pipeline."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import modal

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

# An App groups deployable Modal functions under one named deployment.
app = modal.App("modal-hands-on-evaluation")

# Images define remote container environments. Modal requires local source
# mounts after image build steps, so each finished environment adds pipeline.py
# last for fast iteration without baking source into a rebuilt image layer.
worker_image = modal.Image.debian_slim().add_local_python_source("pipeline")
endpoint_image = (
    modal.Image.debian_slim()
    .pip_install("fastapi[standard]>=0.115,<1")
    .add_local_python_source("pipeline")
)


@app.function(image=worker_image, timeout=300)
def process_chunk_remote(task: dict[str, Any]) -> dict[str, Any]:
    """A Modal Function: each invocation processes one independent chunk."""
    return process_chunk(task)


def run_parallel_pipeline(
    text: str,
    input_name: str,
    chunk_size: int,
    simulated_delay_seconds: float,
    execution_mode: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Fan chunks out to Modal workers and assemble their returned results."""
    chunks = split_text(text, chunk_size)
    if not chunks:
        raise ValueError("The document has no extractable text.")
    tasks = make_tasks(chunks, simulated_delay_seconds)

    processing_started = time.perf_counter()
    # .map() submits independent inputs to a Modal Function for parallel work.
    chunk_results = list(process_chunk_remote.map(tasks))
    processing_seconds = time.perf_counter() - processing_started
    report = build_report(
        input_name=input_name,
        text=text,
        chunks=chunks,
        chunk_results=chunk_results,
        execution_mode=execution_mode,
        processing_seconds=processing_seconds,
    )
    metrics = {
        "recorded_at_utc": utc_now(),
        "run_type": execution_mode,
        "chunk_count": len(chunks),
        "chunk_size": chunk_size,
        "simulated_delay_seconds_per_chunk": simulated_delay_seconds,
        "modal_parallel_processing_seconds": round(processing_seconds, 4),
    }
    return report, metrics


@app.local_entrypoint()
def main(
    input_path: str = str(PROJECT_DIR / "sample_input.txt"),
    output_path: str = str(PROJECT_DIR / "results" / "output.json"),
    metrics_path: str = str(PROJECT_DIR / "results" / "metrics.json"),
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    simulated_delay_seconds: float = DEFAULT_SIMULATED_DELAY_SECONDS,
) -> None:
    """Read input locally, invoke Modal workers, and save comparable results."""
    run_started = time.perf_counter()
    preparation_started = time.perf_counter()
    text = load_document_text(input_path)
    preparation_seconds = time.perf_counter() - preparation_started
    report, metrics = run_parallel_pipeline(
        text=text,
        input_name=Path(input_path).name,
        chunk_size=chunk_size,
        simulated_delay_seconds=simulated_delay_seconds,
        execution_mode="modal_parallel_cli",
    )
    metrics.update(
        {
            "input_path": str(Path(input_path).resolve()),
            "input_load_seconds": round(preparation_seconds, 4),
            "end_to_end_inside_entrypoint_seconds": round(
                time.perf_counter() - run_started, 4
            ),
            "output_path": str(Path(output_path).resolve()),
        }
    )
    write_json(output_path, report)
    if Path(output_path).name == "output.json":
        write_json(Path(output_path).with_name("modal_output.json"), report)
    write_json(metrics_path, metrics)
    if Path(metrics_path).name == "metrics.json":
        write_json(Path(metrics_path).with_name("modal_metrics.json"), metrics)
    print("Modal parallel run complete.")
    print(json.dumps(metrics, indent=2))


@app.function(image=endpoint_image, timeout=300)
@modal.fastapi_endpoint(method="POST", docs=True)
def process_document_endpoint(payload: dict[str, Any]) -> dict[str, Any]:
    """Public JSON endpoint for repeated-request and cold-ish latency testing."""
    request_started = time.perf_counter()
    text = str(payload.get("text", "")).strip()
    if not text:
        return {"error": "Provide non-empty text in the JSON field 'text'."}
    chunk_size = int(payload.get("chunk_size", DEFAULT_CHUNK_SIZE))
    delay = float(
        payload.get("simulated_delay_seconds", DEFAULT_SIMULATED_DELAY_SECONDS)
    )
    report, metrics = run_parallel_pipeline(
        text=text,
        input_name=str(payload.get("input_name", "endpoint_input.txt")),
        chunk_size=chunk_size,
        simulated_delay_seconds=delay,
        execution_mode="modal_parallel_web_endpoint",
    )
    metrics["endpoint_request_handler_seconds"] = round(
        time.perf_counter() - request_started, 4
    )
    return {"report": report, "metrics": metrics}
