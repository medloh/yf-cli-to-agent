CHART_INTERVALS = {
    "1d":  "5m",
    "5d":  "15m",
    "3mo": "1d",
    "ytd": "1d",
    "1y":  "1wk",
    "5y":  "1wk",
    "max": "1mo",
}

SECTIONS = {
    "price_overview": {
        "label": "Price & Overview",
        "cli_source": "quote",
        "cli_modules": [],
        "default_on": True,
        "layout": "metrics",
        "fields": {
            "price":        {"label": "Price",      "default_on": True},
            "market_cap":   {"label": "Market Cap", "default_on": True},
            "pe_trailing":  {"label": "P/E (TTM)",  "default_on": True},
            "pe_forward":   {"label": "P/E (Fwd)",  "default_on": True},
            "eps_trailing": {"label": "EPS (TTM)",  "default_on": True},
            "eps_forward":  {"label": "EPS (Fwd)",  "default_on": True},
            "week_52_low":  {"label": "52W Low",    "default_on": True},
            "week_52_high": {"label": "52W High",   "default_on": True},
        },
    },
    "price_chart": {
        "label": "Price Chart",
        "cli_source": "chart",
        "cli_modules": [],
        "default_on": False,
        "layout": "chart",
        "fields": {
            "1d":  {"label": "1 Day",    "default_on": False},
            "5d":  {"label": "5 Day",    "default_on": False},
            "3mo": {"label": "3 Month",  "default_on": True},
            "ytd": {"label": "YTD",      "default_on": False},
            "1y":  {"label": "1 Year",   "default_on": True},
            "5y":  {"label": "5 Year",   "default_on": False},
            "max": {"label": "All Time", "default_on": False},
        },
    },
    "financial_health": {
        "label": "Financial Health",
        "cli_source": "quote_summary",
        "cli_modules": ["financialData", "summaryDetail"],
        "default_on": True,
        "layout": "metrics",
        "fields": {
            "total_cash":     {"label": "Cash",            "default_on": True},
            "total_debt":     {"label": "Total Debt",      "default_on": True},
            "free_cashflow":  {"label": "Free Cash Flow",  "default_on": True},
            "dividend_rate":  {"label": "Dividend/Share",  "default_on": True},
            "dividend_yield": {"label": "Dividend Yield",  "default_on": True},
            "payout_ratio":   {"label": "Payout Ratio",    "default_on": True},
        },
    },
    "annual_financials": {
        "label": "Annual Financials",
        "cli_source": "quote_summary",
        "cli_modules": ["earnings"],
        "default_on": False,
        "layout": "table",
        "available_layouts": ["table", "bar"],
        "fields": {
            "revenue":    {"label": "Revenue",    "default_on": True},
            "net_income": {"label": "Net Income", "default_on": True},
            "margin":     {"label": "Margin",     "default_on": True},
        },
    },
    "quarterly_financials": {
        "label": "Quarterly Financials",
        "cli_source": "quote_summary",
        "cli_modules": ["earnings"],
        "default_on": False,
        "layout": "table",
        "available_layouts": ["table", "bar"],
        "fields": {
            "revenue":    {"label": "Revenue",    "default_on": True},
            "net_income": {"label": "Net Income", "default_on": True},
            "margin":     {"label": "Margin",     "default_on": True},
        },
    },
    "analyst_estimates": {
        "label": "Analyst Estimates",
        "cli_source": "quote_summary",
        "cli_modules": ["earningsTrend"],
        "default_on": False,
        "layout": "table",
        "available_layouts": ["table", "bar"],
        "fields": {
            "eps_est":    {"label": "EPS Est.",     "default_on": True},
            "rev_est":    {"label": "Revenue Est.", "default_on": True},
            "eps_growth": {"label": "EPS Growth",   "default_on": True},
            "rev_growth": {"label": "Rev Growth",   "default_on": True},
        },
    },
}


def commands_for(selected_sections, symbol, field_selections=None):
    """
    Returns list of (cmd_str, source_key, detail) for the minimum set
    of CLI calls needed. Deduplicates quote_summary modules across
    sections that share the same source. Generates one chart command
    per selected chart period.
    """
    needs_quote = any(
        SECTIONS[s]["cli_source"] == "quote" for s in selected_sections
        if s in SECTIONS
    )
    summary_modules = []
    seen = set()
    for s in selected_sections:
        if s not in SECTIONS:
            continue
        cfg = SECTIONS[s]
        if cfg["cli_source"] == "quote_summary":
            for m in cfg["cli_modules"]:
                if m not in seen:
                    summary_modules.append(m)
                    seen.add(m)

    commands = []
    if needs_quote:
        cmd = f"yahoo-finance-pp-cli quote --symbols {symbol} --agent"
        commands.append((cmd, "quote", []))
    if summary_modules:
        mods = ",".join(summary_modules)
        cmd = (
            f"yahoo-finance-pp-cli quote summary {symbol}"
            f" --modules {mods} --agent"
        )
        commands.append((cmd, "quote_summary", summary_modules))

    if "price_chart" in selected_sections:
        if field_selections and field_selections.get("price_chart"):
            periods = field_selections["price_chart"]
        else:
            periods = [
                fk for fk, fcfg in SECTIONS["price_chart"]["fields"].items()
                if fcfg["default_on"]
            ]
        for period in periods:
            interval = CHART_INTERVALS.get(period, "1d")
            cmd = (
                f"yahoo-finance-pp-cli chart {symbol}"
                f" --range {period} --interval {interval} --agent"
            )
            commands.append((cmd, "chart", period))

    return commands
