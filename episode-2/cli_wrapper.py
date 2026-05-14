import json
import os
import shutil
import subprocess


def _binary():
    path = shutil.which("yahoo-finance-pp-cli")
    if path:
        return path
    candidate = os.path.join(
        os.path.expanduser("~"), "go", "bin", "yahoo-finance-pp-cli.exe"
    )
    if os.path.exists(candidate):
        return candidate
    raise FileNotFoundError(
        "yahoo-finance-pp-cli not found on PATH or in ~/go/bin. "
        "Run: go install ./cmd/yahoo-finance-pp-cli from the yahoo-finance source directory."
    )


def _run(*args):
    cmd = [_binary()] + list(args) + ["--agent"]
    cmd_str = "yahoo-finance-pp-cli " + " ".join(str(a) for a in args) + " --agent"
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"CLI exited with code {result.returncode}")
    return json.loads(result.stdout), cmd_str


def get_quote(symbol):
    data, cmd_str = _run("quote", "--symbols", symbol)
    results = data["results"]["quoteResponse"]["result"]
    if not results:
        raise ValueError(f"No quote data found for {symbol!r}")
    return results[0], cmd_str, data


def get_chart(symbol, range_key, interval):
    data, cmd_str = _run("chart", symbol, "--range", range_key, "--interval", interval)
    return data, cmd_str


def get_summary(symbol, modules=None):
    all_modules = [
        "financialData",
        "summaryDetail",
        "earnings",
        "earningsTrend",
        "incomeStatementHistory",
        "incomeStatementHistoryQuarterly",
    ]
    mods = ",".join(modules if modules else all_modules)
    data, cmd_str = _run("quote", "summary", symbol, "--modules", mods)
    results = data["results"]["quoteSummary"]["result"]
    if not results:
        raise ValueError(f"No summary data found for {symbol!r}")
    return results[0], cmd_str, data
