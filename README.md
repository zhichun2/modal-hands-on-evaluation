# Modal Hands-On Evaluation: Document Processing Pipeline

This is a small, no-paid-API experiment for evaluating Modal as Python-first
serverless compute for AI-native teams. It turns a text file or small PDF into
a structured mock-summary report, runs identical chunk work locally and on
Modal, and exposes a JSON web endpoint for latency testing.

The mock summarizer extracts keywords and selects leading sentences. A default
`0.15` second delay per chunk represents an inference-like workload so remote
parallelism is observable without an LLM key. Use `--simulated-delay-seconds 0`
to measure dispatch overhead without the simulation.

## Two Versions Are Kept Separately

This project intentionally keeps the original local parser alongside the Modal
evaluation version. Building or testing Modal does not remove the local tool.

| Workflow | Command file | Python environment | Account required | Preserved output |
| --- | --- | --- | --- | --- |
| Local parser | `local_baseline.py` | `.venv` | No | `results/local_output.json`, `results/local_metrics.json` |
| Modal remote pipeline | `app.py` | `.venv-modal` | Yes | `results/modal_output.json`, `results/modal_metrics.json` |

Both versions reuse `pipeline.py` for identical extraction, chunking, and mock
summary behavior. This is deliberate: differences observed in the benchmark
should reflect local sequential execution versus Modal remote orchestration,
not two different document algorithms.

To continue using the original local parser at any time:

```bash
cd /path/to/modal-hands-on-evaluation
source .venv/bin/activate
python local_baseline.py --input-path "/path/to/your-document.pdf"
```

To work on Modal instead, start a new Terminal session or run `deactivate`,
then activate `.venv-modal`. Do not run both environments in the same shell at
the same time.

## What This Demo Tests

- Python onboarding and authentication friction with Modal.
- One-chunk-per-Function parallel execution using `Function.map()`.
- Local sequential versus remote parallel execution of the same logic.
- Deployment of a `@modal.fastapi_endpoint` web function.
- Cold-ish first HTTP request latency versus immediate repeated requests.
- Logs, errors, dashboard visibility, and total configuration burden.

## Files

| File | Purpose |
| --- | --- |
| `pipeline.py` | Shared input loading, splitting, deterministic summarization, and JSON output. |
| `local_baseline.py` | Sequential local benchmark; works on `.txt` and `.pdf`. |
| `app.py` | Modal workers, remote job entrypoint, and POST web endpoint. |
| `modal_quickstart_check.py` | Modal dashboard's minimal remote-worker onboarding check, kept separate from the document pipeline. |
| `sample_input.txt` | Input sized to produce several chunks. |
| `results/` | Generated reports, timing logs, and endpoint responses. |
| `notes_template.md` | Fill-in evidence table for the case study. |
| `requirements-local.txt` | PDF-only dependency for testing locally before installing Modal. |
| `MODAL_EVALUATION_HANDOFF_FOR_SLIDES.md` | Narrative hands-on findings brief ready to provide to GPT for slide development. |
| `MODAL_EVALUATION_FACTS_FOR_GPT.json` | Structured timings, timeline, findings, and diligence questions for reuse in GPT. |

Project configuration is intentionally limited to `requirements.txt`. Modal
authentication typically creates a user-level `~/.modal.toml` credential file;
record that as platform setup rather than project configuration.

## Setup

### Local Parser Setup

From this project directory:

```bash
cd modal-hands-on-evaluation
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-local.txt
python local_baseline.py
```

The local-only installation is separate on purpose: if Modal installation has
a platform or compiler dependency issue, you can still evaluate local PDF
processing and record Modal setup friction accurately.

### Modal Cloud Evaluation Setup

On the first evaluation attempt on this machine, `.venv` was created with an
Intel (`x86_64`) Python and installing Modal failed while trying to compile
`cbor2` without Rust. The Mac already had a native Apple Silicon Python, which
successfully installed a prebuilt `cbor2` package. Use this dedicated
environment for Modal commands:

```bash
cd /path/to/modal-hands-on-evaluation
/opt/homebrew/bin/python3 -m venv .venv-modal
source .venv-modal/bin/activate
python -m pip install -r requirements.txt
modal setup
```

As of the logged experiment on May 26, 2026, `.venv-modal` has already been
created on this machine and contains Modal SDK `1.4.3`, so resume with:

```bash
cd /path/to/modal-hands-on-evaluation
source .venv-modal/bin/activate
modal setup
```

`modal setup` signs in or creates an account and configures the local token.
Modal documentation also describes `modal token new` for token setup.

After authentication, first run Modal's small onboarding check independently
of the document demo:

```bash
modal run modal_quickstart_check.py
```

Success should print `the square is 1764`. Then proceed to `modal run app.py`
to evaluate the document-processing pipeline.

During the first submitted pipeline run, Modal successfully initialized the
app and built the endpoint image but remote workers could not import the local
`pipeline.py` helper module. The application now includes it with
`Image.add_local_python_source("pipeline")`, a Modal-specific packaging step
required for imported local Python source. A follow-up attempt also established
that Modal requires local-source mounts to be added after dependency build
steps unless `copy=True` is used, so the endpoint installs FastAPI first and
adds `pipeline.py` last.

To record time-to-first-success honestly, start a timer before environment
setup and enter the elapsed time in `notes_template.md`. Installation and
authentication are deliberately not hidden by the Python scripts.

## Run Locally

Run the sequential baseline:

```bash
/usr/bin/time -p python local_baseline.py 2>&1 | tee results/local_first_run.txt
```

It writes:

- `results/output.json`: latest structured report.
- `results/metrics.json`: latest timing measurements.
- `results/local_output.json` and `results/local_metrics.json`: preserved local snapshots.
- `results/local_first_run.txt`: console and whole-command elapsed time.

Test a PDF after installing dependencies:

```bash
python local_baseline.py --input-path /absolute/path/to/small_document.pdf
```

### Troubleshooting Dependency Installation

Use `python -m pip`, rather than bare `pip`, to ensure dependencies install in
the same environment that runs the script:

```bash
which python
python -m pip show pypdf modal
```

During the first test on an `x86_64` Python 3.11 macOS environment, installing
the current Modal package selected a `cbor2` source build and failed because a
Rust compiler was not available. This prevented `pypdf` from being installed
in the combined `requirements.txt` transaction. The local parser unblock is:

```bash
python -m pip install -r requirements-local.txt
```

Treat resolving the Modal installation itself as a genuine onboarding and
deployment-friction observation. For this machine, using native Apple Silicon
Python for `.venv-modal` resolved it by receiving a prebuilt dependency wheel.

For a more visible concurrency experiment, increase both the chunk count and
mock workload consistently in both run modes:

```bash
python local_baseline.py --chunk-size 500 --simulated-delay-seconds 0.5
```

## Run On Modal

The `main` entrypoint reads the local input, then fans chunks out to the
`process_chunk_remote` Modal Function. Results are assembled and saved locally
for direct comparison with the baseline.

```bash
/usr/bin/time -p modal run app.py 2>&1 | tee results/modal_first_run.txt
```

Run with identical heavier settings for a clearer sequential/parallel
comparison:

```bash
/usr/bin/time -p modal run app.py \
  --chunk-size 500 \
  --simulated-delay-seconds 0.5 \
  2>&1 | tee results/modal_parallel_heavier_run.txt
```

The Modal CLI run updates `results/output.json` and `results/metrics.json` and
also preserves `results/modal_output.json` and `results/modal_metrics.json`,
so they can be compared with the local snapshots.

## Deploy And Call The Endpoint

Deploy the persistent app and record total deploy time:

```bash
/usr/bin/time -p modal deploy app.py 2>&1 | tee results/modal_first_deploy.txt
```

The deploy output prints a public URL created for
`process_document_endpoint`. Set that exact URL:

```bash
export MODAL_ENDPOINT_URL='https://PASTE-YOUR-MODAL-ENDPOINT-URL-HERE'
python -c 'import json; print(json.dumps({"input_name":"sample_input.txt","text":open("sample_input.txt").read(),"chunk_size":500,"simulated_delay_seconds":0.5}))' > results/endpoint_payload.json
```

Measure a first request and an immediate repeat:

```bash
curl -sS -X POST "$MODAL_ENDPOINT_URL" \
  -H 'Content-Type: application/json' \
  --data-binary @results/endpoint_payload.json \
  -o results/endpoint_first_response.json \
  -w 'first_request_total_seconds=%{time_total}\n' | tee results/endpoint_timings.txt

curl -sS -X POST "$MODAL_ENDPOINT_URL" \
  -H 'Content-Type: application/json' \
  --data-binary @results/endpoint_payload.json \
  -o results/endpoint_repeat_response.json \
  -w 'repeat_request_total_seconds=%{time_total}\n' | tee -a results/endpoint_timings.txt
```

The endpoint accepts document text in JSON for an uncomplicated HTTP test.
PDF extraction is supported by the CLI paths and is performed locally before
chunks are submitted remotely.

## Metrics To Collect

| Question | Evidence to retain |
| --- | --- |
| Time to first successful local run | Manual timer plus `results/local_first_run.txt`. |
| Time to first successful Modal run | Manual timer including auth plus `results/modal_first_run.txt`. |
| Local sequential processing time | `local_sequential_processing_seconds` in `results/local_metrics.json`. |
| Modal parallel processing time | `modal_parallel_processing_seconds` in `results/modal_metrics.json`. |
| First deploy time | `results/modal_first_deploy.txt`. |
| Cold-ish versus repeat request latency | `results/endpoint_timings.txt` and endpoint JSON responses. |
| Configuration required | This README, `requirements.txt`, and whether `~/.modal.toml` was needed. |
| Errors and recovery experience | Add each failure, fix, and relevant log/dashboard evidence to `notes_template.md`. |

For a fair processing comparison, use the same `--chunk-size` and
`--simulated-delay-seconds` values locally and remotely. Whole-command time is
also valuable: it captures image creation, scheduling, network, and CLI
experience that internal function timing does not.

## Evaluation Notes

Complete [notes_template.md](notes_template.md) while the experience is fresh.
Pay particular attention to:

- Onboarding experience and time to first useful result.
- Docs friction and whether concepts were easy to find.
- Setup, authentication, dependency, and deployment friction.
- Error messages, logs, dashboard visibility, and recovery path.
- Developer experience when switching between local and remote execution.
- Performance observations across baseline, parallel map, and HTTP calls.
- What felt strong and what felt weak.
- Questions to ask Modal or customers during diligence.

## Design Limits

This is evaluation code, not a production document service. The web endpoint
is public after deployment, accepts plain JSON text, and has no authentication,
storage, OCR, PII controls, model quality evaluation, retry design, or cost
guardrails. Do not submit sensitive documents to it.

## Modal Documentation Used

- [Apps, Functions, and entrypoints](https://modal.com/docs/guide/apps)
- [Web Functions](https://modal.com/docs/guide/webhooks)
- [Managing deployments](https://modal.com/docs/guide/managing-deployments)
- [Invoking deployed functions](https://modal.com/docs/guide/trigger-deployed-functions)
