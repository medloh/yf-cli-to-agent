# Episode 2 — Local Webapp Stock Report

**YouTube:** https://www.youtube.com/watch?v=o0re4J8iiNo

A Python + Streamlit webapp that uses the Yahoo Finance CLI as its
data source. Design custom report templates, run them against any
ticker, and see every CLI command that fired — all in one interface.

## What's Covered

- Why a CLI beats a Python library for data pipelines
- The 4-file architecture: `cli_wrapper.py`, `report_config.py`,
  `report.py`, `app.py`
- A 3-tab Streamlit app: Design, Run Report, CLI Activity
- Price charts, bar charts for financials, analyst estimates

## Running the App

From the project root:

```powershell
uv run --directory episode-2 streamlit run app.py
```

Streamlit will open a browser tab at `http://localhost:8501`.

## The Four Files

| File | Job |
|------|-----|
| `cli_wrapper.py` | Calls the CLI binary, returns JSON + command string |
| `report_config.py` | Maps report sections to the CLI commands they need |
| `report.py` | Shapes data returned from the CLI for display |
| `app.py` | Streamlit UI — Design, Run Report, CLI Activity tabs |

## Architecture

**Design phase** (no network calls):
- `app.py` reads `report_config.py` to build the section editor

**Run phase** (triggered by clicking Run Report):
- `cli_wrapper.py` fires the required CLI commands
- `report.py` shapes the JSON responses for display

## Prerequisites

- Yahoo Finance CLI installed and on PATH (see [Episode 1](../episode-1/))
- Python 3.11+
- [uv](https://github.com/astral-sh/uv)

Install dependencies:

```powershell
uv pip install -r episode-2/requirements.txt
```
