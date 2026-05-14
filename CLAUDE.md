# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working
with code in this repository.

## Project Goal

3 part series, using CLIs with Claude:
1: Setup Yahoo Finance CLI and test it.
2: Use CLI to make reports based on report description or template
  - probably using Streamlit as local webapp
3: Use CLI as tool in one or more AI Agents

## External Dependency: yahoo-finance CLI

All market data comes from the `yahoo-finance-pp-cli` binary (from the
`printing-press-library` repo). The binary must be on `PATH`.

Build and install from the local clone:

```powershell
cd C:\Users\driek\dev\github.com\printing-press-library\library\commerce\yahoo-finance
go install ./cmd/yahoo-finance-pp-cli
go install ./cmd/yahoo-finance-pp-mcp   # optional, for MCP use
```

Requires Go to be installed (`go version` to verify). The Go installer
on Windows adds `%USERPROFILE%\go\bin` to PATH automatically.

**Always pass `--agent` when calling from scripts** — it expands to
`--json --compact --no-input --no-color --yes`, which is required for
machine-readable output.

Auth: no API key needed. Yahoo uses a crumb/cookie session bootstrapped
on first request. If rate-limited, use `yahoo-finance auth login-chrome`
as a fallback.

## CLI → Report Field Mapping

| Report field                   | CLI command                                                         |
|-------------------------------|---------------------------------------------------------------------|
| Current quote, market cap     | `yahoo-finance-pp-cli quote --symbols AAPL --agent`                        |
| Cash, debt, dividend, payout  | `yahoo-finance-pp-cli quote summary AAPL --agent` (financialData + summaryDetail modules) |
| Annual earnings & revenue     | `yahoo-finance-pp-cli fundamentals AAPL --type annualTotalRevenue,annualEPS --agent` |
| Quarterly earnings & revenue  | `yahoo-finance-pp-cli fundamentals AAPL --type quarterlyTotalRevenue,quarterlyEPS --agent` |
| Projected earnings & revenue  | `yahoo-finance-pp-cli quote summary AAPL --agent` (earningsTrend module)   |

## MCP Server (optional exploration path)

The CLI ships an MCP server for interactive exploration inside Claude
Code. Install (from local clone, see above) then register with:

```powershell
claude mcp add yahoo-finance yahoo-finance-pp-mcp
```

This is useful for inspecting raw API responses before locking in the
Python script's field extraction logic.

## Architecture

```
episode-1/        # CLI setup docs only, no code
episode-2/        # Streamlit webapp
  cli_wrapper.py  # subprocess calls to yahoo-finance binary, returns dicts
  report_config.py# maps report sections to CLI commands
  report.py       # assembles and formats the report from wrapper output
  app.py          # Streamlit UI — Design, Run Report, CLI Activity tabs
episode-3/        # Claude AI agent (coming soon)
```
