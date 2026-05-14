# Episode 1 — CLI Setup & Testing

**YouTube:** *(link after publishing)*

This episode covers installing and exploring the Printing Press Yahoo
Finance CLI. There is no application code in this episode — it's all
about getting the CLI running and understanding how it works.

## What's Covered

- Installing the `yahoo-finance-pp-cli` binary from the
  printing-press-library
- Basic CLI commands: `quote`, `quote summary`, `chart`, `fundamentals`
- The `--agent` flag and why it matters for scripting and AI agents
- The SKILL.md — how the CLI documents itself for AI agents
- Auth: how Yahoo's crumb/cookie session works, and the
  `yahoo-finance auth login-chrome` fallback

## Installing the CLI

From the yahoo-finance directory in your local clone of the library:

```powershell
cd path\to\printing-press-library\library\commerce\yahoo-finance
go install ./cmd/yahoo-finance-pp-cli
```

Verify:

```powershell
yahoo-finance-pp-cli --help
```

## Key Commands

```powershell
# Current quote
yahoo-finance-pp-cli quote --symbols AAPL --agent

# Summary modules (financials, earnings, estimates)
yahoo-finance-pp-cli quote summary AAPL --agent

# Price chart
yahoo-finance-pp-cli chart AAPL --range 1y --interval 1wk --agent
```

The `--agent` flag expands to `--json --compact --no-input --no-color
--yes`, producing clean machine-readable output.

## Links

- [Printing Press Library](https://github.com/mvanhorn/printing-press-library)
- [Yahoo Finance SKILL.md](https://github.com/mvanhorn/printing-press-library/blob/main/library/commerce/yahoo-finance/SKILL.md)
