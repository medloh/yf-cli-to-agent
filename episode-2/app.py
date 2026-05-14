import altair as alt
import pandas as pd
import streamlit as st
from datetime import datetime

from cli_wrapper import get_chart, get_quote, get_summary
from report_config import CHART_INTERVALS
from designs import delete as delete_design
from designs import load_all as load_all_designs
from designs import save as save_design
from report import build
from report_config import SECTIONS, commands_for  # noqa: F401 (commands_for kept for future use)

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(page_title="Stock Report", layout="wide", page_icon="📈")

st.markdown("""
<style>
.yf-header {
    background-color: #6001D2;
    color: white;
    padding: 12px 24px;
    margin: -1rem -1rem 1.5rem -1rem;
    font-size: 1.3rem;
    font-weight: 700;
    letter-spacing: 0.5px;
}
.yf-header span { color: #C8A8F9; font-weight: 400; font-size: 1rem; }

h2, h3 { color: #6001D2 !important; border-bottom: 2px solid #E8D5FF; padding-bottom: 4px; }

[data-testid="stMetricDelta"] svg { display: none; }
[data-testid="stMetricDelta"] > div { font-weight: 600; }
[data-testid="stMetricDelta"][data-direction="increase"] { color: #09B83E !important; }
[data-testid="stMetricDelta"][data-direction="decrease"] { color: #EF0000 !important; }
[data-testid="stMetricValue"] { font-size: 1.4rem !important; font-weight: 700; color: #1A1A1A; }
[data-testid="stMetricLabel"] { font-size: 0.75rem !important; color: #666; text-transform: uppercase; letter-spacing: 0.5px; }

button[kind="primaryFormSubmit"], button[kind="primary"] {
    background-color: #6001D2 !important; border: none !important;
}
button[kind="primaryFormSubmit"]:hover { background-color: #4A00A8 !important; }

[data-testid="stDataFrame"] th { background-color: #6001D2 !important; color: white !important; }

hr { border-color: #E8D5FF !important; }

.cli-cmd {
    font-family: 'Courier New', monospace;
    font-size: 0.82rem;
    background: #1e1e2e;
    color: #C8A8F9;
    padding: 8px 14px;
    border-radius: 6px;
    border-left: 3px solid #6001D2;
    margin-bottom: 6px;
    word-break: break-all;
}
.design-card {
    background: #f8f4ff;
    border: 1px solid #E8D5FF;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 8px;
}
.design-card-active {
    background: #ede0ff;
    border: 2px solid #6001D2;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 8px;
}
.design-subtitle {
    font-size: 0.75rem;
    color: #888;
    margin-top: 2px;
}
.run-header {
    font-size: 0.8rem;
    font-weight: 600;
    color: #6001D2;
    letter-spacing: 0.5px;
    text-transform: uppercase;
    margin-bottom: 4px;
}
</style>
<div class="yf-header">📈 Stock Report Builder <span>powered by Yahoo Finance</span></div>
""", unsafe_allow_html=True)


# ── Formatters ────────────────────────────────────────────────────────────────

def _fmt_price(val):
    return f"${val:,.2f}" if val is not None else "N/A"


def _fmt_large(val):
    if val is None:
        return "N/A"
    av = abs(val)
    if av >= 1e12:
        return f"${val / 1e12:.2f}T"
    if av >= 1e9:
        return f"${val / 1e9:.2f}B"
    if av >= 1e6:
        return f"${val / 1e6:.2f}M"
    if av >= 1e3:
        return f"${val / 1e3:.2f}K"
    return f"${val:,.2f}"


def _fmt_pct(val):
    return f"{val * 100:.2f}%" if val is not None else "N/A"


PERIOD_LABELS = {
    "0q": "Current Qtr",
    "+1q": "Next Qtr",
    "0y": "Current Year",
    "+1y": "Next Year",
}


# ── Session state init ────────────────────────────────────────────────────────

if "cli_log" not in st.session_state:
    st.session_state.cli_log = []
if "report_result" not in st.session_state:
    st.session_state.report_result = None  # persists last rendered report


# ── Report rendering helpers ──────────────────────────────────────────────────

def _render_price_overview(fv):
    tiles = []
    ov_change = fv.get("change")
    ov_change_pct = fv.get("change_pct")
    if "price" in fv:
        delta = None
        if ov_change is not None:
            delta = (
                f"{ov_change:+.2f}  ({ov_change_pct:+.2f}%)"
                if ov_change_pct is not None else f"{ov_change:+.2f}"
            )
        tiles.append(("Price", _fmt_price(fv["price"]), delta))
    if "market_cap" in fv:
        tiles.append(("Market Cap", _fmt_large(fv["market_cap"]), None))
    if "pe_trailing" in fv:
        v = fv["pe_trailing"]
        tiles.append(("P/E (TTM)", f"{v:.1f}" if v else "N/A", None))
    if "pe_forward" in fv:
        v = fv["pe_forward"]
        tiles.append(("P/E (Fwd)", f"{v:.1f}" if v else "N/A", None))
    if "eps_trailing" in fv:
        v = fv["eps_trailing"]
        tiles.append(("EPS (TTM)", f"${v:.2f}" if v else "N/A", None))
    if "eps_forward" in fv:
        v = fv["eps_forward"]
        tiles.append(("EPS (Fwd)", f"${v:.2f}" if v else "N/A", None))
    if "week_52_low" in fv:
        tiles.append(("52W Low", _fmt_price(fv["week_52_low"]), None))
    if "week_52_high" in fv:
        tiles.append(("52W High", _fmt_price(fv["week_52_high"]), None))
    if tiles:
        cols = st.columns(min(len(tiles), 4))
        for i, (label, value, delta) in enumerate(tiles):
            cols[i % 4].metric(label, value, delta)


def _render_financial_health(fh):
    tiles = []
    if "total_cash" in fh:
        tiles.append(("Cash", _fmt_large(fh["total_cash"])))
    if "total_debt" in fh:
        tiles.append(("Total Debt", _fmt_large(fh["total_debt"])))
    if "free_cashflow" in fh:
        tiles.append(("Free Cash Flow", _fmt_large(fh["free_cashflow"])))
    if "dividend_rate" in fh:
        v = fh["dividend_rate"]
        tiles.append(("Dividend/Share", f"${v:.2f}" if v else "N/A"))
    if "dividend_yield" in fh:
        tiles.append(("Dividend Yield", _fmt_pct(fh["dividend_yield"])))
    if "payout_ratio" in fh:
        tiles.append(("Payout Ratio", _fmt_pct(fh["payout_ratio"])))
    if tiles:
        cols = st.columns(min(len(tiles), 3))
        for i, (label, value) in enumerate(tiles):
            cols[i % 3].metric(label, value)


def _render_table(rows, col_map):
    if not rows:
        st.write("No data available.")
        return
    table_rows = []
    for row in rows:
        tr = {}
        for k, v in row.items():
            if k in col_map:
                label, fmt = col_map[k]
                tr[label] = fmt(v) if fmt else v
        table_rows.append(tr)
    st.dataframe(
        pd.DataFrame(table_rows), hide_index=True, use_container_width=True
    )


_CHART_PERIOD_LABELS = {
    "1d": "1 Day", "5d": "5 Day", "3mo": "3 Month",
    "ytd": "YTD", "1y": "1 Year", "5y": "5 Year", "max": "All Time",
}

_CHART_X_FORMAT = {
    "1d":  "%I:%M %p",
    "5d":  "%a %b %d",
    "3mo": "%b %d",
    "ytd": "%b %d",
    "1y":  "%b %Y",
    "5y":  "%b %Y",
    "max": "%Y",
}

_CHART_TOOLTIP_FORMAT = {
    "1d":  "%b %d, %I:%M %p",
    "5d":  "%a %b %d, %I:%M %p",
    "3mo": "%b %d, %Y",
    "ytd": "%b %d, %Y",
    "1y":  "%b %d, %Y",
    "5y":  "%b %Y",
    "max": "%b %Y",
}


def _render_single_chart(raw_data, period="1y"):
    try:
        result = raw_data["results"]["chart"]["result"]
    except (KeyError, TypeError):
        st.warning("Unexpected chart response structure.")
        return
    if not result:
        st.warning("No chart data returned.")
        return
    r = result[0]
    timestamps = r.get("timestamp", [])
    closes = r.get("indicators", {}).get("quote", [{}])[0].get("close", [])

    # Filter out None AND NaN — both can appear in Yahoo's responses
    rows = [
        {"Date": pd.Timestamp.fromtimestamp(ts), "Price": float(close)}
        for ts, close in zip(timestamps, closes)
        if close is not None and close == close  # `close == close` is False for NaN
    ]
    if not rows:
        st.warning("No price data in response.")
        return

    try:
        df = pd.DataFrame(rows)
        lo, hi = df["Price"].min(), df["Price"].max()
        pad = (hi - lo) * 0.05 or hi * 0.01

        y_enc = alt.Y(
            "Price:Q",
            scale=alt.Scale(domain=[lo - pad, hi + pad]),
            axis=alt.Axis(format="$,.2f", title=None),
        )

        if period == "5d":
            # Integer index eliminates closed-market axis gaps
            df = df.reset_index(drop=True)
            df["i"] = df.index
            df["tip"] = df["Date"].dt.strftime("%a %b %d, %I:%M %p")

            day_starts, prev_day = [], None
            for _, row in df.iterrows():
                d = row["Date"].date()
                if d != prev_day:
                    day_starts.append(
                        (int(row["i"]), row["Date"].strftime("%a %b %d"))
                    )
                    prev_day = d

            tick_vals = [v for v, _ in day_starts]
            label_expr = (
                " : ".join(
                    f"datum.value === {v} ? '{lbl}'" for v, lbl in day_starts
                ) + " : ''"
            )

            chart = (
                alt.Chart(df)
                .mark_line(color="#6001D2", strokeWidth=1.5)
                .encode(
                    x=alt.X("i:Q", axis=alt.Axis(
                        values=tick_vals, labelExpr=label_expr,
                        title=None, grid=False,
                    )),
                    y=y_enc,
                    tooltip=[
                        alt.Tooltip("tip:N", title="Date/Time"),
                        alt.Tooltip("Price:Q", format="$,.2f", title="Close"),
                    ],
                )
                .properties(height=320)
            )

        elif period == "1d":
            chart = (
                alt.Chart(df)
                .mark_line(color="#6001D2", strokeWidth=1.5)
                .encode(
                    x=alt.X("Date:T", axis=alt.Axis(
                        format=_CHART_X_FORMAT["1d"], title=None, grid=False,
                    )),
                    y=y_enc,
                    tooltip=[
                        alt.Tooltip("Date:T",
                                    format=_CHART_TOOLTIP_FORMAT["1d"],
                                    title="Time"),
                        alt.Tooltip("Price:Q", format="$,.2f", title="Close"),
                    ],
                )
                .properties(height=320)
            )

        else:
            chart = (
                alt.Chart(df)
                .mark_line(color="#6001D2", strokeWidth=1.5)
                .encode(
                    x=alt.X("Date:T", axis=alt.Axis(
                        format=_CHART_X_FORMAT.get(period, "%b %Y"),
                        title=None, grid=False,
                    )),
                    y=y_enc,
                    tooltip=[
                        alt.Tooltip("Date:T",
                                    format=_CHART_TOOLTIP_FORMAT.get(
                                        period, "%b %d, %Y"),
                                    title="Date"),
                        alt.Tooltip("Price:Q", format="$,.2f", title="Close"),
                    ],
                )
                .properties(height=320)
            )

        st.altair_chart(chart, use_container_width=True)

    except Exception as e:
        st.warning(f"Chart render error: {e}")


def _render_charts(chart_data):
    """Render chart section. chart_data is {period: raw_response|None}."""
    if not chart_data:
        return
    st.subheader("Price Chart")
    periods = list(chart_data.keys())
    labels = [_CHART_PERIOD_LABELS.get(p, p) for p in periods]

    # Radio selector avoids the Streamlit/Altair tab state-drop bug where
    # area charts inside st.tabs flicker and disappear on tab switch.
    selected_label = st.radio(
        "period", labels, horizontal=True, label_visibility="collapsed",
        key="chart_period_radio",
    )
    period = periods[labels.index(selected_label)]

    rr = st.session_state.report_result
    if rr:
        _, btn_col = st.columns([8, 1])
        if btn_col.button("↻", key="reload_chart_btn", help="Reload chart"):
            interval = CHART_INTERVALS.get(period, "1d")
            with st.spinner("Reloading…"):
                try:
                    raw, cmd = get_chart(rr["symbol"], period, interval)
                    chart_data[period] = raw
                    rr["chart_data"][period] = raw
                    rr["run_cmds"].append({"cmd_str": cmd, "raw": raw})
                    st.session_state.report_result = rr
                except Exception as e:
                    st.error(str(e))

    data = chart_data.get(period)
    if data is None:
        st.warning("Chart failed to load — click ↻ to retry.")
    else:
        _render_single_chart(data, period)
    st.divider()


def _scale_for_chart(df, col):
    """Return (scaled df with 'Scaled' column, unit label)."""
    max_val = df[col].abs().max()
    if max_val >= 1e12:
        df = df.copy(); df["Scaled"] = df[col] / 1e12; unit = "Trillions ($T)"
    elif max_val >= 1e9:
        df = df.copy(); df["Scaled"] = df[col] / 1e9;  unit = "Billions ($B)"
    elif max_val >= 1e6:
        df = df.copy(); df["Scaled"] = df[col] / 1e6;  unit = "Millions ($M)"
    else:
        df = df.copy(); df["Scaled"] = df[col];         unit = "Dollars ($)"
    return df, unit


def _render_financials_bar(rows, period_key):
    records = []
    for row in rows:
        label = str(row.get(period_key, ""))
        for metric, key in [("Revenue", "revenue"), ("Net Income", "net_income")]:
            val = row.get(key)
            if val is not None:
                records.append({"Period": label, "Metric": metric, "Raw": val})
    if not records:
        st.write("No data available.")
        return
    df = pd.DataFrame(records)
    df, unit = _scale_for_chart(df, "Raw")
    chart = (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("Period:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Scaled:Q", title=unit),
            color=alt.Color("Metric:N", scale=alt.Scale(
                domain=["Revenue", "Net Income"],
                range=["#6001D2", "#2dd4bf"],
            ), legend=alt.Legend(title=None, orient="top")),
            xOffset="Metric:N",
            tooltip=[
                alt.Tooltip("Period:N"),
                alt.Tooltip("Metric:N"),
                alt.Tooltip("Scaled:Q", format=",.2f", title=unit),
            ],
        )
        .properties(height=300)
        .configure_view(strokeWidth=0)
    )
    st.altair_chart(chart, use_container_width=True)


def _render_estimates_bar(rows):
    period_order = ["0q", "+1q", "0y", "+1y"]
    rows_sorted = sorted(
        rows, key=lambda r: period_order.index(r["period"])
        if r["period"] in period_order else 99
    )

    has_rev = any(r.get("rev_est") is not None for r in rows_sorted)
    has_eps = any(r.get("eps_est") is not None for r in rows_sorted)

    col_left, col_right = st.columns(2) if (has_rev and has_eps) else (st, st)

    def _bar(container, data, title, color):
        if not data:
            return
        df = pd.DataFrame(data)
        df, unit = _scale_for_chart(df, "Raw")
        chart = (
            alt.Chart(df)
            .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3, color=color)
            .encode(
                x=alt.X("Period:N", title=None,
                        sort=list(PERIOD_LABELS.values()),
                        axis=alt.Axis(labelAngle=0)),
                y=alt.Y("Scaled:Q", title=unit),
                tooltip=[
                    alt.Tooltip("Period:N"),
                    alt.Tooltip("Scaled:Q", format=",.2f", title=unit),
                ],
            )
            .properties(height=260, title=alt.Title(title, fontSize=13))
            .configure_view(strokeWidth=0)
        )
        container.altair_chart(chart, use_container_width=True)

    if has_rev:
        rev_data = [
            {"Period": PERIOD_LABELS.get(r["period"], r["period"]),
             "Raw": r["rev_est"]}
            for r in rows_sorted if r.get("rev_est") is not None
        ]
        _bar(col_left, rev_data, "Revenue Estimate", "#6001D2")

    if has_eps:
        eps_data = [
            {"Period": PERIOD_LABELS.get(r["period"], r["period"]),
             "Raw": r["eps_est"]}
            for r in rows_sorted if r.get("eps_est") is not None
        ]
        _bar(col_right, eps_data, "EPS Estimate", "#2dd4bf")


def _render_report(r, symbol="", chart_data=None, section_layouts=None):
    section_layouts = section_layouts or {}
    ov = r.get("price_overview", {})
    name_str = ov.get("name", "")
    sym_str = ov.get("symbol", "") or symbol
    if name_str or sym_str:
        st.subheader(f"{name_str}  ({sym_str})" if name_str else sym_str)

    if chart_data:
        _render_charts(chart_data)

    if "price_overview" in r:
        st.subheader("Price & Overview")
        _render_price_overview(r["price_overview"])
        st.divider()

    if "financial_health" in r:
        st.subheader("Financial Health")
        _render_financial_health(r["financial_health"])
        st.divider()

    if "annual_financials" in r:
        st.subheader("Annual Financials")
        if section_layouts.get("annual_financials") == "bar":
            _render_financials_bar(r["annual_financials"], "year")
        else:
            _render_table(r["annual_financials"], {
                "year":       ("Year",       None),
                "revenue":    ("Revenue",    _fmt_large),
                "net_income": ("Net Income", _fmt_large),
                "margin":     ("Margin",     _fmt_pct),
            })
        st.divider()

    if "quarterly_financials" in r:
        st.subheader("Quarterly Financials")
        if section_layouts.get("quarterly_financials") == "bar":
            _render_financials_bar(r["quarterly_financials"], "quarter")
        else:
            _render_table(r["quarterly_financials"], {
                "quarter":    ("Quarter",    None),
                "revenue":    ("Revenue",    _fmt_large),
                "net_income": ("Net Income", _fmt_large),
                "margin":     ("Margin",     _fmt_pct),
            })
        st.divider()

    if "analyst_estimates" in r:
        st.subheader("Analyst Estimates")
        rows = r["analyst_estimates"]
        if rows:
            if section_layouts.get("analyst_estimates") == "bar":
                _render_estimates_bar(rows)
            else:
                table_rows = []
                for e in rows:
                    tr = {"Period": PERIOD_LABELS.get(e.get("period"), e.get("period"))}
                    if "end_date" in e:
                        tr["End Date"] = e["end_date"]
                    if "eps_est" in e:
                        tr["EPS Est."] = f"${e['eps_est']:.2f}" if e["eps_est"] else "N/A"
                    if "rev_est" in e:
                        tr["Revenue Est."] = _fmt_large(e["rev_est"])
                    if "eps_growth" in e:
                        tr["EPS Growth"] = _fmt_pct(e["eps_growth"])
                    if "rev_growth" in e:
                        tr["Rev Growth"] = _fmt_pct(e["rev_growth"])
                    table_rows.append(tr)
                st.dataframe(
                    pd.DataFrame(table_rows),
                    hide_index=True,
                    use_container_width=True,
                )
        else:
            st.write("No analyst estimates available.")
        st.divider()


# ── Design tab helpers ────────────────────────────────────────────────────────

def _load_design_into_editor(design):
    """Pre-populate editor widget keys from a saved design."""
    st.session_state["editor_name"] = design.get("name", "")
    for sk, sec_cfg in SECTIONS.items():
        sec_state = design.get("sections", {}).get(sk, {})
        st.session_state[f"edit_sec_{sk}"] = sec_state.get(
            "enabled", sec_cfg["default_on"]
        )
        for fk, fcfg in sec_cfg["fields"].items():
            st.session_state[f"edit_field_{sk}_{fk}"] = sec_state.get(
                "fields", {}
            ).get(fk, fcfg["default_on"])
        if "available_layouts" in sec_cfg:
            st.session_state[f"edit_layout_{sk}"] = sec_state.get(
                "layout", sec_cfg["layout"]
            )


def _reset_editor():
    """Reset editor to defaults (new design state)."""
    st.session_state["editor_name"] = ""
    for sk, sec_cfg in SECTIONS.items():
        st.session_state[f"edit_sec_{sk}"] = sec_cfg["default_on"]
        for fk, fcfg in sec_cfg["fields"].items():
            st.session_state[f"edit_field_{sk}_{fk}"] = fcfg["default_on"]
        if "available_layouts" in sec_cfg:
            st.session_state[f"edit_layout_{sk}"] = sec_cfg["layout"]


def _collect_editor_design():
    """Read current editor widget state into a design dict."""
    name = st.session_state.get("editor_name", "").strip()
    sections = {}
    for sk, sec_cfg in SECTIONS.items():
        enabled = st.session_state.get(f"edit_sec_{sk}", sec_cfg["default_on"])
        fields = {
            fk: st.session_state.get(
                f"edit_field_{sk}_{fk}", fcfg["default_on"]
            )
            for fk, fcfg in sec_cfg["fields"].items()
        }
        layout = st.session_state.get(f"edit_layout_{sk}", sec_cfg["layout"])
        sections[sk] = {"enabled": enabled, "layout": layout, "fields": fields}
    return {"name": name, "sections": sections}


def _design_summary(design):
    """Short human-readable list of enabled sections."""
    parts = [
        SECTIONS[sk]["label"]
        for sk, s in design.get("sections", {}).items()
        if s.get("enabled") and sk in SECTIONS
    ]
    return ", ".join(parts) if parts else "No sections selected"


# ── Apply any pending load/reset before widgets render ────────────────────────

if "pending_load" in st.session_state:
    _load_design_into_editor(st.session_state.pop("pending_load"))

if st.session_state.pop("pending_reset", False):
    _reset_editor()


# ── Tabs ──────────────────────────────────────────────────────────────────────

tab_design, tab_run, tab_cli = st.tabs(["🎨  Design", "▶  Run Report", "📋  CLI Activity"])


# ═════════════════════════════════════════════════════════════════════════════
# TAB 1 — DESIGN
# ═════════════════════════════════════════════════════════════════════════════

with tab_design:
    col_list, col_editor = st.columns([1, 2], gap="large")

    # ── Saved designs list ────────────────────────────────────────────────────
    with col_list:
        st.markdown("### Saved Designs")
        all_designs = load_all_designs()

        if not all_designs:
            st.caption("No saved designs yet.")
        else:
            for dname, dval in all_designs.items():
                is_active = st.session_state.get("editor_name", "") == dname
                card_class = "design-card-active" if is_active else "design-card"
                summary = _design_summary(dval)
                st.markdown(
                    f'<div class="{card_class}">'
                    f'<strong>{dname}</strong>'
                    f'<div class="design-subtitle">{summary}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                btn_col1, btn_col2 = st.columns(2)
                if btn_col1.button("Load", key=f"load_{dname}", use_container_width=True):
                    st.session_state["pending_load"] = dval
                    st.rerun()
                if btn_col2.button("Delete", key=f"del_{dname}", use_container_width=True):
                    delete_design(dname)
                    if st.session_state.get("editor_name") == dname:
                        st.session_state["pending_reset"] = True
                    st.rerun()

        st.markdown("---")
        if st.button("＋ New Design", use_container_width=True):
            st.session_state["pending_reset"] = True
            st.rerun()

    # ── Design editor ─────────────────────────────────────────────────────────
    with col_editor:
        st.markdown("### Report Editor")

        design_name = st.text_input(
            "Design Name",
            placeholder="e.g. Value Investor",
            key="editor_name",
        )

        st.markdown("**Sections & Fields**")

        for sk, sec_cfg in SECTIONS.items():
            enabled = st.checkbox(
                sec_cfg["label"],
                key=f"edit_sec_{sk}",
            )
            with st.expander("Fields", expanded=False):
                fcols = st.columns(2)
                for i, (fk, fcfg) in enumerate(sec_cfg["fields"].items()):
                    fcols[i % 2].checkbox(
                        fcfg["label"],
                        key=f"edit_field_{sk}_{fk}",
                        disabled=not enabled,
                    )
            if "available_layouts" in sec_cfg:
                st.radio(
                    "Display as",
                    options=sec_cfg["available_layouts"],
                    format_func=lambda x: "Table" if x == "table" else "Bar Chart",
                    key=f"edit_layout_{sk}",
                    horizontal=True,
                    disabled=not enabled,
                )

        st.markdown("---")
        if st.button("💾  Save Design", type="primary", use_container_width=False):
            design = _collect_editor_design()
            if not design["name"]:
                st.error("Enter a design name before saving.")
            elif not any(
                s["enabled"] for s in design["sections"].values()
            ):
                st.error("Enable at least one section before saving.")
            else:
                save_design(design)
                st.session_state["save_success"] = True
                st.rerun()

        if st.session_state.pop("save_success", None):
            st.success("Design saved", icon="✅")


# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — RUN REPORT
# ═════════════════════════════════════════════════════════════════════════════

with tab_run:
    all_designs = load_all_designs()

    if not all_designs:
        st.info("No designs saved yet. Go to the **Design** tab to create one.")
    else:
        design_names = list(all_designs.keys())

        # Design selector outside form so preview updates reactively
        selected_design_name = st.selectbox(
            "Report Design", design_names, key="run_design_select"
        )
        design = all_designs[selected_design_name]
        st.markdown(f"**{selected_design_name}** — {_design_summary(design)}")

        with st.form("run_form"):
            col_sym, col_btn = st.columns([3, 1], vertical_alignment="bottom")
            ticker_input = col_sym.text_input("Ticker Symbol", placeholder="AAPL")
            run_submitted = col_btn.form_submit_button(
                "Run Report", use_container_width=True
            )

        if run_submitted:
            symbol = ticker_input.upper().strip()
            if not symbol:
                st.warning("Enter a ticker symbol.")
            else:
                selected_sections = [
                    sk for sk, s in design["sections"].items()
                    if s.get("enabled")
                ]
                selected_fields = {
                    sk: [fk for fk, on in s["fields"].items() if on] or None
                    for sk, s in design["sections"].items()
                    if s.get("enabled")
                }
                section_layouts = {
                    sk: s.get("layout", "table")
                    for sk, s in design["sections"].items()
                    if s.get("enabled")
                }

                with st.spinner(f"Fetching {symbol}..."):
                    needs_quote = any(
                        SECTIONS[s]["cli_source"] == "quote"
                        for s in selected_sections
                    )
                    summary_modules: list[str] = []
                    seen: set[str] = set()
                    for s in selected_sections:
                        if SECTIONS[s]["cli_source"] == "quote_summary":
                            for m in SECTIONS[s]["cli_modules"]:
                                if m not in seen:
                                    summary_modules.append(m)
                                    seen.add(m)

                    quote = None
                    summary = None
                    raw_quote = None
                    raw_summary = None
                    run_cmds = []

                    chart_data = {}
                    chart_periods = (
                        [fk for fk, on in design["sections"]
                         .get("price_chart", {}).get("fields", {}).items() if on]
                        if "price_chart" in selected_sections else []
                    )

                    try:
                        if needs_quote:
                            quote, q_cmd, raw_quote = get_quote(symbol)
                            run_cmds.append({"cmd_str": q_cmd, "raw": raw_quote})
                        if summary_modules:
                            summary, s_cmd, raw_summary = get_summary(
                                symbol, summary_modules
                            )
                            run_cmds.append({"cmd_str": s_cmd, "raw": raw_summary})
                    except Exception as e:
                        st.error(str(e))
                        st.stop()

                    # Fetch charts individually so one failure doesn't
                    # block the others
                    for period in chart_periods:
                        interval = CHART_INTERVALS.get(period, "1d")
                        try:
                            raw_chart, c_cmd = get_chart(symbol, period, interval)
                            chart_data[period] = raw_chart
                            run_cmds.append({"cmd_str": c_cmd, "raw": raw_chart})
                        except Exception:
                            chart_data[period] = None  # shows reload button

                    r = build(
                        quote or {},
                        summary or {},
                        sections=selected_sections,
                        fields=selected_fields,
                    )

                st.session_state.cli_log.append({
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                    "symbol": symbol,
                    "design_name": selected_design_name,
                    "commands": run_cmds,
                })
                st.session_state.report_result = {
                    "r": r,
                    "symbol": symbol,
                    "chart_data": chart_data,
                    "section_layouts": section_layouts,
                    "run_cmds": run_cmds,
                }

        # Render last report (persists across reruns)
        if st.session_state.report_result:
            rr = st.session_state.report_result
            st.divider()
            _render_report(
                rr["r"], rr["symbol"],
                chart_data=rr["chart_data"] or None,
                section_layouts=rr["section_layouts"],
            )


# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — CLI ACTIVITY
# ═════════════════════════════════════════════════════════════════════════════

with tab_cli:
    log = st.session_state.cli_log

    if not log:
        st.info("No reports run yet this session. Go to **Run Report** to fetch data.")
    else:
        st.markdown(f"**{len(log)} run(s) this session**")
        col_clear, _ = st.columns([1, 4])
        if col_clear.button("Clear log"):
            st.session_state.cli_log = []
            st.rerun()

        st.markdown("---")

        for entry in reversed(log):
            label = (
                f"{entry['timestamp']}  ·  "
                f"**{entry['symbol']}**  ·  "
                f"{entry['design_name']}  ·  "
                f"{len(entry['commands'])} command(s)"
            )
            with st.expander(label, expanded=False):
                for item in entry["commands"]:
                    st.markdown(
                        f'<div class="cli-cmd">$ {item["cmd_str"]}</div>',
                        unsafe_allow_html=True,
                    )
                    if item.get("raw") is not None:
                        with st.expander("Raw JSON response", expanded=False):
                            st.json(item["raw"])
