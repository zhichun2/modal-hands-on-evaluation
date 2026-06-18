# Modal Labs Hands-On Evaluation: Slide-Development Handoff

## Purpose

This document summarizes a hands-on product evaluation of Modal Labs for an
investment case study. It is intended to be supplied to GPT as source material
for creating slides. The experiment tested whether Modal feels useful and
usable for a Python-first AI-native team building a simple document-processing
workflow.

## Executive Takeaway

Modal demonstrated a compelling workflow once the application was deployed as
a persistent endpoint: an immediate repeat request processed the same mocked
parallel workload in `2.9851s`, versus `5.20s` for local sequential execution.
However, the hands-on path revealed meaningful onboarding and performance
friction: installation initially failed due to a platform-specific dependency
build issue; the first remote run failed because an imported local module was
not automatically included; and the first deployed endpoint request took
`10.3973s`, showing significant cold-ish latency.

The initial impression is balanced:

- Strong fit signal for warmed services and genuinely parallel AI workloads.
- Less attractive for small one-off jobs where remote startup dominates.
- Python-first developer model is compact, but production-ready use requires
  learning Modal-specific image and source-packaging behavior.

## Product Tested

### Demo Application

A lightweight "AI document processing pipeline" was built with:

- Text or PDF input loading.
- Text chunking.
- Deterministic mock summarization, avoiding paid APIs.
- Local sequential processing for comparison.
- Modal remote chunk workers invoked with `.map()`.
- A Modal web endpoint accepting document text over HTTP.
- Timing and JSON result capture.

### Modal Functionality Used

| Modal product primitive | Role in the test |
| --- | --- |
| `modal.App` | Defined the deployable Modal application. |
| `modal.Image.debian_slim()` | Defined remote container environments. |
| `Image.pip_install(...)` | Installed FastAPI into the endpoint image. |
| `Image.add_local_python_source("pipeline")` | Made imported local helper code available in remote containers. |
| `@app.function` | Defined the remote per-chunk worker. |
| `Function.map(...)` | Invoked chunk processing in remote parallel tasks. |
| `@app.local_entrypoint()` | Enabled CLI-triggered remote processing. |
| `@modal.fastapi_endpoint(method="POST")` | Exposed a persistent HTTP endpoint. |
| `modal run` | Executed ephemeral development runs. |
| `modal deploy` | Deployed a persistent endpoint. |

### Test Caveats

- The "summarization" is deterministic mock logic, not an LLM call.
- A controlled sleep simulates per-chunk inference latency.
- No GPU workloads, model loading, OCR, secrets, volumes, scaling limits,
  cost controls, or sensitive-document handling were tested.
- Endpoint requests used non-sensitive sample text, not the resume PDF.

## Timeline Of Hands-On Experience

All timestamps are on May 26, 2026 in Hawaii Standard Time (HST), unless
otherwise noted.

| Time | Step | Outcome | User-Experience Observation |
| --- | --- | --- | --- |
| 10:56 AM | Local PDF run on resume | Success: 6 chunks; `4.4290s` total, `0.9232s` simulated processing | Local parser worked after PDF dependency was isolated from Modal installation. |
| 3:08:29 PM | Modal evaluation formally started | Existing `.venv` inspected | Modal SDK was unavailable in original environment. |
| 3:08-3:09 PM | Install Modal SDK in original Python environment | Failed | `cbor2` attempted a source build and required Rust under `x86_64` Python 3.11. |
| 3:09:20 PM | Create native Apple Silicon `.venv-modal` and install SDK | Success: Modal SDK `1.4.3` loaded | Switching to native `arm64` Python obtained a prebuilt `cbor2` wheel; SDK readiness achieved about 51 seconds after formal start with Codex assistance. |
| 3:13 PM | Review Modal dashboard onboarding instructions | Clear getting-started path identified | Dashboard directed user to install client, authenticate through browser, and run a minimal remote worker example; it also prompted adding a payment method to unlock more free credits. |
| Before first remote run | Authentication | Success, inferred from authenticated run creation | Exact authentication elapsed time was not separately captured. |
| After 3:13 PM | First `modal run app.py` | Failed after reaching Modal | Image built and functions were created, but workers crash-looped with missing imported `pipeline.py`. Total time: `22.01s`; image build: `9.15s`. |
| After first failure | First correction attempt | Failed quickly with clear error | Modal explained that `add_local_*` must be applied after image build steps or use `copy=True`. Failure surfaced in `2.52s`. |
| 3:18 PM | First corrected successful `modal run app.py` | Success: 6 chunks remotely processed | `7.63s` full command time; `3.7031s` internal parallel processing. |
| 3:19 PM | Heavier local benchmark | Success: 10 chunks, `0.5s` simulated delay | `5.20s` full command time; `5.0616s` processing. |
| 3:20 PM | Matched heavier Modal CLI run | Success, but slower than local | `8.94s` full command time; `5.4494s` processing. |
| 3:24 PM | Immediate repeated heavier Modal CLI run | Success; internal performance improved | `8.29s` full command time; `4.6542s` processing. Internal compute was faster than local, but full user-visible time remained slower. |
| 3:27 PM | First `modal deploy app.py` | Success | Modal reported `4.387s` deployment; command wall-clock `5.29s`. |
| 3:28 PM | First deployed endpoint request | Success, cold-ish latency evident | `10.397333s` HTTP total; `4.7671s` endpoint handler time. |
| 3:28 PM | Immediate endpoint repeat request | Success, much faster | `2.985145s` HTTP total; `2.1356s` handler time. |

## Performance Results

### Matched Heavier Workload

Workload: sample text split into `10` chunks with `0.5s` simulated processing
delay per chunk.

| Execution path | Processing / handler time | User-visible wall-clock time | Observation |
| --- | ---: | ---: | --- |
| Local sequential script | `5.0616s` processing | `5.20s` | Baseline. |
| Modal CLI run, first matched run | `5.4494s` processing | `8.94s` | Slower than local; orchestration dominated. |
| Modal CLI run, immediate repeat | `4.6542s` processing | `8.29s` | Processing `8.0%` faster than local, but full command `59.4%` slower. |
| Deployed endpoint, first request | `4.7671s` handler | `10.397333s` | Cold-ish first-request penalty material. |
| Deployed endpoint, immediate repeat | `2.1356s` handler | `2.985145s` | Strongest result: `42.6%` faster wall-clock than local baseline. |

### Key Comparisons

| Comparison | Calculation | Result |
| --- | --- | ---: |
| Repeat endpoint vs first endpoint | `10.397333s - 2.985145s` | `7.412188s` faster; `71.3%` reduction |
| Repeat endpoint vs local sequential | `5.20s - 2.985145s` | `2.214855s` faster; `42.6%` reduction |
| Repeat endpoint vs repeated Modal CLI run | `8.29s - 2.985145s` | `5.304855s` faster; `64.0%` reduction |
| Repeat Modal CLI internal processing vs local processing | `5.0616s - 4.6542s` | `0.4074s` faster; `8.0%` reduction |

### Performance Interpretation

The application is too small for ephemeral remote invocation to win on
end-to-end latency. `modal run` repeated setup and orchestration work that
outweighed per-chunk savings. Once exposed through a deployed endpoint and
invoked again while warm, the parallel remote path materially outperformed the
sequential local path. This suggests Modal's advantage is more likely to
appear in warmed serving paths, larger jobs, GPU-bound inference, or bursty
parallel workloads rather than very small one-off scripts.

## User Experience Findings

### What Felt Strong

| Area | Evidence | Interpretation |
| --- | --- | --- |
| Python abstraction model | App, functions, images, `.map()`, and endpoint lived in a readable Python file | Appropriate developer ergonomics for AI-native Python teams. |
| Deployment after configuration was fixed | First successful deployment completed in `5.29s` wall-clock | Fast path from corrected code to reachable service. |
| Endpoint creation | CLI printed the endpoint URL immediately on deployment | Low friction to expose a working workflow remotely. |
| Warm endpoint performance | Repeat request completed in `2.985145s`, versus local `5.20s` | Demonstrated practical benefit of parallel execution in a served context. |
| CLI feedback and links | CLI showed created functions, mounts, endpoint URL, and dashboard run/deployment URLs | Helpful initial observability and workflow transparency. |
| One error message was highly actionable | Modal explained the precise `add_local_*` image ordering rule | Good recovery experience once the failure was surfaced locally. |

### What Felt Weak Or Frictional

| Area | Evidence | Interpretation |
| --- | --- | --- |
| Local installation compatibility | Modal dependency `cbor2` failed to build in the original `x86_64` Python environment due to missing Rust | Time-to-first-value may suffer for users whose Python/platform combination does not receive wheels. |
| Additional environment management | A separate native `arm64` `.venv-modal` was needed while retaining `.venv` for local parsing | Adds complexity for a new user. |
| Local source packaging knowledge | Initial remote run failed because `pipeline.py` was not automatically included in the container | Multi-file applications require learning Modal-specific packaging behavior. |
| First-request latency | First endpoint request took `10.397333s` versus `2.985145s` repeated | Cold-ish behavior could impair interactive user experiences unless mitigated. |
| Ephemeral CLI economics/latency for small tasks | Repeated heavier CLI run took `8.29s` versus local `5.20s` | Small one-off tasks may not justify remote orchestration. |
| Credit/payment prompt | Dashboard indicated only `$1` of `$30/mo` free credits available until payment method is added | Worth exploring for adoption friction and cost visibility. No payment method was required for this small experiment. |

## Setup And Error Recovery Details

### Installation Friction

Original local environment:

- Python `3.11.4`, `x86_64`.
- PDF parsing worked with `pypdf` installed separately.
- Full `requirements.txt` installation failed when Modal's `cbor2` dependency
  attempted to build locally without a Rust compiler.

Working Modal environment:

- `/opt/homebrew/bin/python3`, Python `3.13.1`, native `arm64`.
- Separate environment: `.venv-modal`.
- Successfully installed Modal SDK `1.4.3` and a prebuilt `cbor2` wheel.

### Remote Packaging Failures

Failure 1:

```text
ModuleNotFoundError: No module named 'pipeline'
```

Cause: `app.py` imported local source code that Modal had not included in its
remote worker container.

Resolution:

```python
worker_image = modal.Image.debian_slim().add_local_python_source("pipeline")
```

Failure 2:

Modal rejected an endpoint image that added local source and then attempted a
dependency build step. Modal explained that local sources should be added last
unless `copy=True` is used.

Resolution:

```python
endpoint_image = (
    modal.Image.debian_slim()
    .pip_install("fastapi[standard]>=0.115,<1")
    .add_local_python_source("pipeline")
)
```

### Error Recovery Assessment

The first error required platform knowledge or documentation lookup. The
second error was unusually helpful: the message explained both the cause and
two remediation options. Overall, Modal appears learnable, but its simplest
experience is strongest for single-file apps; moving to normal multi-module
code introduces packaging concepts the user must understand.

## Investment Interpretation

### Early Positive Signals

- Modal's product abstraction maps naturally to Python AI workflows:
  independent document chunks become mapped remote functions; a Python
  decorator exposes an endpoint.
- Once working, deployment was fast and a persistent web endpoint was easy to
  reach.
- Warm request behavior demonstrated real performance benefit versus a local
  sequential path on the selected workload.
- The CLI exposed useful operational context without requiring a separate
  infrastructure setup.

### Early Risks Or Questions

- How predictable are cold starts for real model images, especially GPU
  inference and interactive endpoints?
- How common are installation compatibility issues across customer
  development environments, and how are they mitigated?
- Are local-module/image packaging concepts a recurring onboarding barrier for
  teams moving from notebooks to applications?
- How does Modal communicate, budget, and cap cost as `.map()` parallelism
  scales?
- How do customers manage authentication, PII, retention, secrets, and
  compliance for document workflows?
- What observability exists for container startup attribution, retries,
  failure patterns, and cost per request at production scale?
- Which workloads remain on Modal long term versus migrate elsewhere once
  usage becomes predictable?

## Suggested Slide Storyline

1. **Why Test Modal?** Python-first serverless compute hypothesis for
   AI-native teams.
2. **What I Built.** Local vs Modal document-processing pipeline with remote
   per-chunk parallelism and a deployed endpoint.
3. **Time To First Working Experience.** Installation friction, authentication,
   packaging errors, and recovery path.
4. **Matched Performance Test.** Local sequential vs Modal ephemeral CLI runs.
5. **Key Insight: Deployment Changes The Picture.** Cold-ish endpoint
   `10.40s` vs repeat endpoint `2.99s`, repeat faster than local `5.20s`.
6. **Developer Experience Assessment.** Compact Python abstractions and useful
   CLI visibility, balanced against packaging and cold-start friction.
7. **Investment Implications And Diligence Questions.** Strength for warmed or
   heavier parallel AI workloads; validate costs, latency reliability,
   observability, and enterprise controls.

## Source Files And Evidence

Project folder:

```text
/path/to/modal-hands-on-evaluation
```

| Evidence file | Contents |
| --- | --- |
| `app.py` | Modal implementation used in the experiment. |
| `local_baseline.py` | Local sequential baseline implementation. |
| `pipeline.py` | Shared processing logic, keeping comparison behavior consistent. |
| `notes_template.md` | Full running evaluation log. |
| `results/local_heavier_run.txt` | Terminal output for matched local heavier baseline. |
| `results/modal_first_run.txt` | Failed first Modal run with module-import failure. |
| `results/modal_recovery_run.txt` | First successful corrected Modal run. |
| `results/modal_parallel_heavier_run.txt` | Matched heavier Modal CLI run. |
| `results/modal_parallel_heavier_repeat_run.txt` | Immediate repeated heavier Modal CLI run. |
| `results/modal_first_deploy.txt` | Successful deploy output and elapsed time. |
| `results/endpoint_timings.txt` | HTTP timing lines for first and repeat endpoint request. |
| `results/endpoint_first_response.json` | First endpoint JSON response including handler metrics. |
| `results/endpoint_repeat_response.json` | Repeat endpoint JSON response including handler metrics. |
| `results/endpoint_metrics_summary.json` | Computed endpoint comparison metrics. |
| `results/modal_heavier_repeat_metrics.json` | Computed CLI-repeat comparison metrics. |

## Prompt To Give GPT For Slide Creation

Use the contents of this document as the source of truth for a concise
investment case study presentation on Modal Labs. Create slides that clearly
separate observed evidence from interpretation. Emphasize the product
evaluation journey, the user-experience friction encountered, the performance
data, and the central insight that Modal performed best for the warmed deployed
endpoint rather than ephemeral small CLI runs. Do not imply that GPU inference,
cost economics, enterprise security, or production reliability were tested.

