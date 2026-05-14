def _raw(obj, *keys, default=None):
    for key in keys:
        if not isinstance(obj, dict):
            return default
        obj = obj.get(key, {})
    if isinstance(obj, dict):
        return obj.get("raw", default)
    return obj if obj is not None else default


def _pick(d, fields):
    """Return d filtered to only keys in fields (or all keys if fields is None)."""
    if fields is None:
        return d
    return {k: v for k, v in d.items() if k in fields}


def _build_price_overview(quote, fields=None):
    all_fields = {
        "name":        quote.get("longName") or quote.get("shortName", ""),
        "symbol":      quote.get("symbol", ""),
        "price":       quote.get("regularMarketPrice"),
        "change":      quote.get("regularMarketChange"),
        "change_pct":  quote.get("regularMarketChangePercent"),
        "market_cap":  quote.get("marketCap"),
        "pe_trailing": quote.get("trailingPE"),
        "pe_forward":  quote.get("forwardPE"),
        "eps_trailing":quote.get("epsTrailingTwelveMonths"),
        "eps_forward": quote.get("epsForward"),
        "week_52_low": quote.get("fiftyTwoWeekLow"),
        "week_52_high":quote.get("fiftyTwoWeekHigh"),
    }
    base = {k: all_fields[k] for k in ("name", "symbol", "change", "change_pct")}
    return base | _pick(
        {k: v for k, v in all_fields.items() if k not in base},
        fields,
    )


def _build_financial_health(summary, fields=None):
    fd = summary.get("financialData", {})
    sd = summary.get("summaryDetail", {})
    all_fields = {
        "total_cash":     _raw(fd, "totalCash"),
        "total_debt":     _raw(fd, "totalDebt"),
        "free_cashflow":  _raw(fd, "freeCashflow"),
        "dividend_rate":  _raw(sd, "dividendRate"),
        "dividend_yield": _raw(sd, "dividendYield"),
        "payout_ratio":   _raw(sd, "payoutRatio"),
    }
    return _pick(all_fields, fields)


def _build_annual_financials(summary, fields=None):
    chart = summary.get("earnings", {}).get("financialsChart", {})
    rows = []
    for row in sorted(chart.get("yearly", []), key=lambda r: r.get("date", 0)):
        all_fields = {
            "year":       row.get("date"),
            "revenue":    _raw(row, "revenue"),
            "net_income": _raw(row, "earnings"),
            "margin":     _raw(row, "profitMargin"),
        }
        base = {"year": all_fields["year"]}
        rows.append(base | _pick(
            {k: v for k, v in all_fields.items() if k != "year"},
            fields,
        ))
    return rows


def _build_quarterly_financials(summary, fields=None):
    chart = summary.get("earnings", {}).get("financialsChart", {})
    rows = []
    for row in chart.get("quarterly", []):
        all_fields = {
            "quarter":    row.get("date"),
            "revenue":    _raw(row, "revenue"),
            "net_income": _raw(row, "earnings"),
            "margin":     _raw(row, "profitMargin"),
        }
        base = {"quarter": all_fields["quarter"]}
        rows.append(base | _pick(
            {k: v for k, v in all_fields.items() if k != "quarter"},
            fields,
        ))
    return rows


def _build_analyst_estimates(summary, fields=None):
    trend = summary.get("earningsTrend", {}).get("trend", [])
    rows = []
    for t in trend:
        all_fields = {
            "eps_est":    _raw(t, "earningsEstimate", "avg"),
            "rev_est":    _raw(t, "revenueEstimate", "avg"),
            "eps_growth": _raw(t, "earningsEstimate", "growth"),
            "rev_growth": _raw(t, "revenueEstimate", "growth"),
        }
        base = {"period": t.get("period"), "end_date": t.get("endDate")}
        rows.append(base | _pick(all_fields, fields))
    return rows


def build(quote, summary, sections=None, fields=None):
    """
    sections: list of section keys to include (None = all)
    fields:   {section_key: set/list of field keys} (None or missing key = all fields)
    """
    if sections is None:
        sections = [
            "price_overview", "financial_health",
            "annual_financials", "quarterly_financials", "analyst_estimates",
        ]
    fields = fields or {}
    result = {}

    if "price_overview" in sections:
        result["price_overview"] = _build_price_overview(
            quote, fields.get("price_overview")
        )
    if "financial_health" in sections:
        result["financial_health"] = _build_financial_health(
            summary, fields.get("financial_health")
        )
    if "annual_financials" in sections:
        result["annual_financials"] = _build_annual_financials(
            summary, fields.get("annual_financials")
        )
    if "quarterly_financials" in sections:
        result["quarterly_financials"] = _build_quarterly_financials(
            summary, fields.get("quarterly_financials")
        )
    if "analyst_estimates" in sections:
        result["analyst_estimates"] = _build_analyst_estimates(
            summary, fields.get("analyst_estimates")
        )
    return result
