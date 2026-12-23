"""Static HTML dashboard."""
import re
from datetime import datetime, timezone
from html import escape

import numpy as np
import pandas as pd

from .config import COST_PER_TURNOVER, MAPPING, OUTPUT_DIR, RELEASE_LAG_MONTHS

# Display names. Short labels and headings use capitalised words; explanatory notes stay as sentences.
SERIES_LABELS = {
    "10y_trsy": "10y Treasury Yield",
    "2y_trsy": "2y Treasury Yield",
    "fed_deficit": "Federal Deficit",
    "real_m2": "Real M2",
    "oil": "Oil (WTI)",
    "cpi": "CPI",
    "wage_nominal": "Hourly Wage, Production Workers",
    "wage_all": "Hourly Wage, All Private",
    "1y_trsy": "1y Treasury Yield (Pre-1976 Proxy)",
    "fed_deficit_nipa": "Federal Deficit, NIPA (Pre-1981 Proxy)",
    "recessions": "NBER Recessions",
    "nasdaq100": "Nasdaq 100",
    "tbill_3m": "3m T-Bill",
    "gs10": "10y Treasury (Monthly Avg)",
    "fed_funds": "Fed Funds Rate (Monthly Avg)",
    "core_cpi": "Core CPI",
    "nfci": "Chicago Fed NFCI",
}
LOG_HEADERS = {
    "signal_month": "Signal Month", "logged_on": "Logged On", "trend": "Trend", "fci": "FCI", "curve": "Curve",
    "volscale": "Vol Scaler", "live": "Live Rule", "suite_v1": "Suite v1", "suite_v1_core50": "Suite v1 + 50% Core",
    "real_rate": "Real Rate", "nfci": "NFCI", "suite_v2": "Suite v2",
}
_UPPER = {"fci": "FCI", "cpi": "CPI", "m2": "M2", "qqq": "QQQ", "nber": "NBER"}
_KEEP_LOWER = {"vs", "x"}


def title_case(text: str) -> str:
    """Capitalise the first letter of each word, leaving acronyms, codes such as 10y-3m and v1, and 'vs' alone."""
    def fix(m):
        w = m.group(0)
        if w.lower() in _UPPER:
            return _UPPER[w.lower()]
        return w if w in _KEEP_LOWER else w[0].upper() + w[1:]
    text = re.sub(r"\b(?:fci|cpi|m2|qqq|nber)\b", lambda m: _UPPER[m.group(0)], text)
    return re.sub(r"(?<![\w'/])[a-z][a-z']*(?![\w/])", fix, text)


PAGES = [("index.html", "QQQ: FCI And Suite")]
_CSS = """
        body { font-family: Arial, sans-serif; margin: 32px; background: #f7f7f7; color: #222; }
        h1, h2 { margin-bottom: 8px; }
        .card { background: white; padding: 18px; margin-bottom: 20px; border-radius: 10px; box-shadow: 0 1px 4px rgba(0,0,0,0.12); overflow-x: auto; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }
        .metric { background: #fafafa; padding: 12px; border-radius: 8px; border: 1px solid #ddd; }
        .metric-label { font-size: 12px; color: #666; }
        .metric-value { font-size: 22px; font-weight: bold; margin-top: 4px; }
        img { width: 100%; max-width: 1000px; display: block; margin: 8px 0; border: 1px solid #ddd; border-radius: 6px; background: white; }
        table { border-collapse: collapse; width: 100%; background: white; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: right; white-space: nowrap; }
        th:first-child, td:first-child { text-align: left; }
        th { background: #eee; }
        .signal { color: SIGNAL; }
        .restrictive { color: #b00020; }
        .easy { color: #147a00; }
        .scroll { overflow-x: auto; }
        .two { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 20px; }
        .note { color: #555; font-size: 14px; line-height: 1.5; }
        .nav { display: flex; gap: 8px; margin: 4px 0 18px; flex-wrap: wrap; }
        .nav a { padding: 6px 12px; border-radius: 16px; background: #fff; border: 1px solid #ccc; color: #222; text-decoration: none; font-size: 14px; }
        .nav a.active { background: #222; color: #fff; border-color: #222; }
"""


def page_css(exposure: float) -> str:
    color = "#147a00" if exposure >= 1 else ("#b00020" if exposure <= 0 else "#b35c00")
    return _CSS.replace("SIGNAL", color)


def nav(active: str) -> str:
    if len(PAGES) < 2:
        return ""
    links = "".join(f'<a href="{h}" class="{"active" if h == active else ""}">{escape(t)}</a>' for h, t in PAGES)
    return f'<div class="nav">{links}</div>'



def format_pct(x):
    return "n/a" if pd.isna(x) else f"{x:.1%}"


def format_metrics(metrics: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=metrics.index)
    out["Months"] = metrics["months"].map(lambda x: f"{int(x)}")
    out["CAGR"] = metrics["cagr"].map(format_pct)
    out["Vol"] = metrics["vol"].map(format_pct)
    out["Sharpe (Excess Over T-Bills)"] = metrics["sharpe"].map(lambda x: "n/a" if pd.isna(x) else f"{x:.2f}")
    out["Max Drawdown"] = metrics["max_drawdown"].map(format_pct)
    out["Time in Market"] = metrics["time_in_market"].map(format_pct)
    out["Switches"] = metrics["switches"].map(lambda x: f"{int(x)}")
    out["Total Return"] = metrics["total_return"].map(format_pct)
    return out


def backtest_table(suite: dict | None, metrics: pd.DataFrame) -> str:
    """Suite v2 (live) and the benchmarks, for the full sample and before / after 2005."""
    from .votes import SUITE_LABELS
    if not suite or not suite.get("periods"):
        return format_metrics(metrics).to_html(index=True, border=0)
    short = {SUITE_LABELS["suite_v2"]: "Suite v2 (Live)",
             SUITE_LABELS["trend_only"]: "Trend Only", SUITE_LABELS["buy_hold"]: "Buy & Hold"}
    html = ""
    for period, sm in suite["periods"].items():
        rows = [i for i in short if i in sm.index]
        t = format_metrics(sm.loc[rows]).rename(index=short, columns={"Sharpe (Excess Over T-Bills)": "Sharpe"})
        html += f"<h3>{escape(period)}</h3><div class='scroll'>{t.to_html(border=0)}</div>"
    return html


def suite_card(suite: dict) -> str:
    from .votes import SUITE_LABELS, VOTES

    V, E = suite["votes"], suite["exposures"]
    ready = E["suite_v2"].dropna() if "suite_v2" in E else pd.Series(dtype=float)
    if ready.empty:
        return ""
    m = ready.index[-1]
    nxt = (m + pd.offsets.MonthBegin(1)).strftime("%b %Y")

    LEVELS = {"real_rate": ("real_rate_level", "{:.2f}%"), "nfci": ("nfci_level", "{:+.2f}"),
              "curve": ("curve_spread", "{:+.2f}")}

    def vote_cell(k):
        v = V.at[m, k] if k in V else np.nan
        if pd.isna(v):
            return "<td>n/a</td>"
        if VOTES[k]["kind"] == "scaler":
            return f"<td>{v:.2f} <span class='note'>(Realised Vol {V.at[m, 'realised_vol']:.0%})</span></td>"
        lvl = ""
        if k in LEVELS and LEVELS[k][0] in V and pd.notna(V.at[m, LEVELS[k][0]]):
            lvl = f" <span class='note'>({LEVELS[k][1].format(V.at[m, LEVELS[k][0]])})</span>"
        return f"<td class='{'easy' if v == 1 else 'restrictive'}'>{'On' if v == 1 else 'Off'}{lvl}</td>"

    vote_rows = "".join(f"<tr><td>{escape(meta['label'])}</td><td>{meta['family']}</td>{vote_cell(k)}</tr>"
                        for k, meta in VOTES.items())
    exp_keys = [k for k in ["suite_v2", "trend_only", "buy_hold"] if k in E and pd.notna(E.at[m, k])]
    exp_rows = "".join(f"<tr><td>{escape(SUITE_LABELS[k])}</td><td>{E.at[m, k]:.0%}</td></tr>" for k in exp_keys)
    log2, perf2 = suite.get("log_v2"), suite.get("perf_v2")
    if log2 is None or log2.empty:
        log2_html = "<p class='note'>The suite v2 log starts with the next build.</p>"
    else:
        p2 = "<p class='note'>No completed month since inception yet.</p>"
        if perf2 is not None and not perf2.empty:
            cum = {k: (1 + perf2[k]).prod() - 1 for k in ("suite_v2", "trend_only", "buy_hold") if k in perf2}
            p2 = ("<table><tr><th>Since Inception (" + str(len(perf2)) + " month(s))</th><th>Return</th></tr>"
                  + "".join(f"<tr><td>{escape(SUITE_LABELS[k])}</td><td>{v:.1%}</td></tr>" for k, v in cum.items()) + "</table>")
        if suite.get("perf_chart"):
            p2 += "<img src='assets/shadow_performance.png' alt='Shadow record cumulative return'>"
        cols = ["signal_month", "logged_on", "trend", "fci", "real_rate", "curve", "nfci", "volscale", "suite_v2"]
        log2_html = (f"<p class='note'>Forward record started {escape(str(log2['signal_month'].iloc[0]))} "
                     f"(<code>data/shadow_log_v2.csv</code>, append-only).</p>" + p2
                     + log2.tail(12)[cols].rename(columns=LOG_HEADERS).to_html(index=False, border=0))

    return f"""
<div class="card">
    <h2>Live Signal (Suite v2): Signal {m:%b %Y}, For {nxt}</h2>
    <p class="note">Suite v2 is the <b>live rule</b> (adopted 2026-12-24; it replaced "FCI and trend"). Exposure is
    the share of QQQ to hold; the rest sits in cash. Each month's row is logged and never rewritten, so the forward
    record builds out-of-sample evidence.
    <b>Suite v2</b>: three equal families (price: trend; policy: FCI and real rate; markets: curve and NFCI), times
    the vol scaler, in steps of a third (0, 33%, 67%, 100%). See <code>research/notes/2026-12-23-stress-candidates.md</code>.</p>
    <h3>Votes</h3>
    <div class="scroll"><table><tr><th>Indicator</th><th>Family</th><th>Reading</th></tr>{vote_rows}</table></div>
    <h3>QQQ Exposure</h3>
    <div class="scroll"><table><tr><th>Rule</th><th>Exposure</th></tr>{exp_rows}</table></div>
    <h3>Forward Record: Suite v2</h3>
    {log2_html}
    <p class="note">Backtest results for these rules are in <b>Backtest Metrics</b> at the bottom of the page.</p>
</div>"""


def latest_signal_row(panel: pd.DataFrame) -> pd.Series:
    """Latest month where both FCI and trend readings exist."""
    return panel.dropna(subset=["fci_ok", "trend_ok"]).iloc[-1]


def build_dashboard_html(panel: pd.DataFrame, metrics: pd.DataFrame, last_obs: pd.DataFrame, flags: pd.DataFrame, suite: dict | None = None):
    latest = latest_signal_row(panel)
    prev_fci = panel["fci"].dropna().loc[: latest.name].iloc[-2]
    latest_month = latest.name.strftime("%b %Y")
    trend_ok = bool(latest["trend_ok"])
    E2 = suite["exposures"]["suite_v2"].dropna() if suite else pd.Series(dtype=float)
    if not E2.empty:
        sig_m = E2.index[-1]
        exposure = float(E2.iloc[-1])
        latest_month = sig_m.strftime("%b %Y")
        Vm = suite["votes"].loc[sig_m]
        fam = (f"Price {Vm['trend']:.0f}/1, Policy {Vm['fci'] + Vm['real_rate']:.0f}/2, "
               f"Markets {Vm['curve'] + Vm['nfci']:.0f}/2; Vol Scaler {Vm['volscale']:.2f}")
    else:
        sig_m, exposure, fam = latest.name, float(latest["fci_ok"] and latest["trend_ok"]), ""
    model_signal = f"{exposure:.0%} QQQ"
    next_month = (sig_m + pd.offsets.MonthBegin(1)).strftime("%b %Y")

    comp = flags.loc[latest.name].map(lambda v: "restrictive" if v == 1 else ("easy" if v == 0 else "n/a"))
    comp_rows = "".join(
        f"<tr><td>{escape(title_case(k.replace('_', ' ')))}</td><td class='{v}'>{v.title() if v != 'n/a' else v}</td></tr>"
        for k, v in comp.items()
    )

    freshness = last_obs.copy()
    freshness["code"] = [MAPPING.get(n, "") for n in freshness.index]
    freshness["release_lag_m"] = [RELEASE_LAG_MONTHS.get(n, "-") for n in freshness.index]
    fresh_rows = "".join(
        f"<tr><td>{escape(SERIES_LABELS.get(n, n))}</td><td>{escape(r.code)}</td>"
        f"<td>{r.last_observation:%Y-%m-%d}</td><td>{r.last_complete_month:%b %Y}</td><td>{r.release_lag_m}</td></tr>"
        for n, r in freshness.iterrows()
    )

    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Insights Dashboard</title>
    <style>{page_css(exposure)}</style>
</head>
<body>

<h1>Financial Conditions Index Dashboard</h1>
{nav("index.html")}
<p>Last Updated: {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}</p>

<div class="card">
    <h2>Current Regime</h2>
    <div class="grid">
        <div class="metric"><div class="metric-label">Signal Month (Latest Complete)</div><div class="metric-value">{latest_month}</div></div>
        <div class="metric"><div class="metric-label">FCI 3m Avg (Previous)</div><div class="metric-value">{latest["fci"]:.2f} <span class="note">({prev_fci:.2f})</span></div></div>
        <div class="metric"><div class="metric-label">Nasdaq vs 10MMA</div><div class="metric-value">{"Above" if trend_ok else "Below"}</div></div>
        <div class="metric"><div class="metric-label">Live Rule (Suite v2) For {next_month}</div><div class="metric-value signal">{model_signal}</div></div>
    </div>
    <p class="note">Votes on: {escape(fam)}. The rest of the position sits in the cash account.</p>
</div>

{suite_card(suite) if suite else ""}

<div class="two">
<div class="card">
    <h2>FCI Components ({latest_month})</h2>
    <table><tr><th>Component</th><th>Reading</th></tr>{comp_rows}</table>
</div>
<div class="card">
    <h2>Data Freshness</h2>
    <table><tr><th>Series</th><th>FRED</th><th>Last Obs</th><th>Last Complete Month</th><th>Release Lag (m)</th></tr>{fresh_rows}</table>
    <p class="note">Incomplete months are dropped. Macro inputs are shifted by their release lag so each
    month's signal only uses data published by that month's end.</p>
</div>
</div>

<div class="card">
    <h2>Votes And Exposure Over Time</h2>
    <img src="assets/vote_heatmap.png" alt="Votes over the last 24 months">
    <img src="assets/exposure_history.png" alt="QQQ exposure by rule, last 10 years">
    <p class="note">Each column is a signal month; the exposure it sets is held the following month.</p>
</div>

<div class="card">
    <h2>Last 3 Years</h2>
    <img src="assets/recent.png" alt="Nasdaq 100, 10-month average and FCI, last 3 years">
    <p class="note">Shading shows months when the live rule (suite v2) held less than 100% QQQ: light at 67%,
    darker at 33%, darkest at 0%.</p>
</div>

<div class="card">
    <h2>FCI Since 1970</h2>
    <img src="assets/fci_history.png" alt="FCI since 1970 with recessions">
    <p class="note">Built as in Paulsen's September 2026 article: a count of eight components that are
    restrictive versus 12 months earlier, averaged over 3 months. Each input is delayed until it would have
    been published, so readings arrive about a month later than in his charts. Before 1976 the 1-year yield
    stands in for the 2-year, and before 1981 the national-accounts deficit for the Treasury one.</p>
</div>

<div class="card">
    <h2>FCI vs Nasdaq 100</h2>
    <img src="assets/fci_vs_nasdaq.png" alt="FCI and Nasdaq 100 since 1986">
</div>

<div class="card">
    <h2>Strategy Equity Curve</h2>
    <img src="assets/strategy_equity_curve.png" alt="Growth of $1 by strategy and relative to buy and hold">
    <p class="note">All of this is in-sample: the rules were chosen with this history in view. The forward
    (out-of-sample) record of the live rule is in the Live Signal card above.</p>
</div>

<div class="card">
    <h2>Drawdown</h2>
    <img src="assets/drawdown.png" alt="Drawdown by strategy">
</div>

<div class="card">
    <h2>Vote Track Record</h2>
    <img src="assets/vote_track_record.png" alt="Chance of a 20% fall by vote, and episode coverage">
    <p class="note">Top: how often a 20%+ fall followed within 12 months when each vote was on versus off,
    using month-end closes. A useful vote shows a clearly higher bar when off. Bottom: whether the vote turned off
    at the market peak or within 3 months after it. Falls are measured on month-end closes from the trailing 12-month
    high, so fast crashes that recovered within the month (1998, 2020) don't appear. "Low Vol" is the volatility
    scaler at full size; "Suite v2 &ge; 50%" treats the suite as on when it holds at least half. This looks back with
    hindsight to judge the votes; it is not a signal. See <code>research/scorecard.md</code> for the full tests.</p>
</div>

<div class="card">
    <h2>Backtest Metrics</h2>
    {backtest_table(suite, metrics)}
    <p class="note">Sharpe is measured on returns above T-bills. Signal at month-end, position held the following month. Out-of-market months earn
    3-month T-bills (TB3MS). Costs {COST_PER_TURNOVER:.2%} per switch. Nasdaq 100 is a price index
    (dividends excluded), which understates buy-and-hold by roughly the dividend yield.
    Revisions to macro data are not modelled (latest vintages are used).
    See <code>research/notes/2026-12-16-baseline-audit.md</code> in the repo.</p>
</div>

</body>
</html>
"""
    (OUTPUT_DIR / "index.html").write_text(html, encoding="utf-8")
