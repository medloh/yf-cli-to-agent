# Yahoo Finance CLI — Python & AI Agent Series

A 3-part YouTube series on using the
[Printing Press Yahoo Finance CLI](https://github.com/mvanhorn/printing-press-library)
as a live data source for Python scripts and AI agents.

Each episode builds on the last. The code for each episode lives in its
own folder.

## The Series

| Episode | Topic | Folder |
|---------|-------|--------|
| [Part 1 — CLI Setup & Testing](#) | Install the CLI, explore commands, understand the `--agent` flag | [episode-1/](episode-1/) |
| [Part 2 — Local Webapp Stock Report](#) | Wire the CLI into a Python + Streamlit app with a customizable report designer | [episode-2/](episode-2/) |
| [Part 3 — Claude AI Agent Tool](#) *(coming soon)* | Give Claude the CLI as a tool and let it decide what to fetch | [episode-3/](episode-3/) |

*(Video links will be added after publishing)*

## Prerequisites

- [Go](https://go.dev/dl/) — required to build the CLI binary
- The [printing-press-library](https://github.com/mvanhorn/printing-press-library)
  repo cloned locally
- Python 3.11+ with [uv](https://github.com/astral-sh/uv) (Episode 2+)

## Installing the Yahoo Finance CLI

From the yahoo-finance directory in your local clone of the library:

```powershell
cd path\to\printing-press-library\library\commerce\yahoo-finance
go install ./cmd/yahoo-finance-pp-cli
```

Verify:

```powershell
yahoo-finance-pp-cli --help
```

The Go installer on Windows adds `%USERPROFILE%\go\bin` to PATH
automatically, so the binary will be available immediately.

## Running the Episode 2 Webapp

From the project root:

```powershell
uv run --directory episode-2 streamlit run app.py
```

## Links

- [Printing Press](https://printingpress.dev/)
- [Printing Press Library on GitHub](https://github.com/mvanhorn/printing-press-library)
- [Yahoo Finance SKILL.md](https://github.com/mvanhorn/printing-press-library/blob/main/library/commerce/yahoo-finance/SKILL.md)
