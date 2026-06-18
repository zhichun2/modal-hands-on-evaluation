# How To Parse A File Locally

Use this guide when you want this project to extract text from a text file or
PDF and generate a simple structured JSON report. This local workflow does not
use Modal cloud services and does not require a Modal account.

## My Resume Command

Open Terminal and run:

```bash
cd /path/to/modal-hands-on-evaluation
source .venv/bin/activate

python local_baseline.py --input-path "/path/to/your-document.pdf"
```

When it works, Terminal prints:

```text
Local baseline complete.
```

along with timing measurements.

## Where To Find The Result

After each successful local run, open these files in the project folder:

| Result file | What it contains |
| --- | --- |
| `results/local_output.json` | The latest local report, including extracted chunk summaries and keywords. |
| `results/local_metrics.json` | Timing measurements for the latest local run. |
| `results/output.json` | Latest report from any run mode; local or Modal. |
| `results/metrics.json` | Latest metrics from any run mode; local or Modal. |

For your resume, the full paths are:

```text
/path/to/modal-hands-on-evaluation/results/local_output.json
/path/to/modal-hands-on-evaluation/results/local_metrics.json
```

Important: running the command again replaces `results/local_output.json` and
`results/local_metrics.json` with the newest local document's results. Rename
or copy an output file first if you want to preserve an earlier report.

## First-Time Setup Or Recovery Steps

The PDF parser has already been installed in this project's `.venv` on this
machine. If you recreate the virtual environment, move the project, or see
`No module named 'pypdf'` again, run:

```bash
cd /path/to/modal-hands-on-evaluation
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-local.txt
```

Then rerun the resume command:

```bash
python local_baseline.py --input-path "/path/to/your-document.pdf"
```

Use `python -m pip` rather than `pip` alone. This helps ensure installation
occurs in the same virtual environment used by `python local_baseline.py`.

## Check That The Correct Environment Is Active

If a dependency error appears, run:

```bash
which python
python -m pip show pypdf
```

The `which python` result should be:

```text
/path/to/modal-hands-on-evaluation/.venv/bin/python
```

`python -m pip show pypdf` should print package information instead of saying
that the package was not found.

## Parsing A Different PDF

Replace only the PDF path:

```bash
python local_baseline.py --input-path "/full/path/to/another-document.pdf"
```

Tip: type `python local_baseline.py --input-path ` in Terminal, then drag a PDF
file from Finder into the Terminal window to insert its path.

## What This Result Means

The project extracts selectable text from the PDF, divides it into chunks, and
creates a basic mock summary based on sentences and keywords. It does not use
an AI model to rewrite or judge your resume.

Scanned PDFs that contain only images may produce little or no useful text
because this project does not perform OCR.

## Modal Is Separate

Local resume parsing needs only `requirements-local.txt`. The separate
`requirements.txt` includes the Modal SDK for the cloud-compute experiment.
The local script `local_baseline.py` remains available independently even
after the Modal version is installed or deployed. Modal work uses a separate
environment named `.venv-modal`; your local command continues to use `.venv`.

On the first Modal installation attempt in this environment, a Modal dependency
called `cbor2` attempted to build locally and failed because a Rust compiler
was not available. That does not block parsing your resume locally.
