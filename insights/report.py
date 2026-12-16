"""Charts and the static HTML dashboard."""
from datetime import datetime, timezone
from html import escape

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.patches as mpatches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .backtest import STRATEGIES  # noqa: E402
from .config import ASSET_DIR, COST_PER_TURNOVER, DATA_DIR, FCI_LOWER, FCI_UPPER, MAPPING, OUTPUT_DIR, RELEASE_LAG_MONTHS  # noqa: E402

STRATEGY_COLORS = {
    "buy_hold": "#7a7a7a",
    "trend": "#e08a1e",
    "fci": "#8a5cc2",
    "fci_trend": "#1f6fb2",
}


def shade_periods(ax, flag: pd.Series, color="grey", alpha=0.2):
    flag = flag.fillna(False).astype(bool)
    in_period, start = False, None
    for date, value in flag.items():
        if value and not in_period:
            start, in_period = date, True
        elif not value and in_period:
            ax.axvspan(start, date, color=color, alpha=alpha, linewidth=0)
            in_period = False
    if in_period:
        ax.axvspan(start, flag.index[-1], color=color, alpha=alpha, linewidth=0)


def plot_fci_vs_nasdaq(panel: pd.DataFrame):
    data = panel.dropna(subset=["fci", "nasdaq100", "ndx_10mma"]).copy()
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True, gridspec_kw={"height_ratios": [1, 1.25]})

    recession_flag = data["recessions"] == 1
    restrictive_flag = data["fci"] >= FCI_UPPER
    shade_periods(ax1, recession_flag, color="grey", alpha=0.22)
    shade_periods(ax2, recession_flag, color="grey", alpha=0.22)
    shade_periods(ax2, restrictive_flag, color="tab:red", alpha=0.08)

    fci_line, = ax1.plot(data.index, data["fci"], linewidth=1.8, label="FCI 3m average (release-lagged)")
    upper_line = ax1.axhline(FCI_UPPER, linestyle="--", linewidth=1.2, color="red", label=f"Restrictive threshold: {FCI_UPPER}")
    lower_line = ax1.axhline(FCI_LOWER, linestyle="--", linewidth=1.2, color="green", label=f"Easy threshold: {FCI_LOWER}")
    recession_patch = mpatches.Patch(color="grey", alpha=0.22, label="NBER recession")
    ax1.set_title("Financial Conditions Index vs Nasdaq 100")
    ax1.set_ylabel("FCI count")
    ax1.set_ylim(-0.25, 8.25)
    ax1.grid(True, alpha=0.3)
    ax1.legend(handles=[fci_line, upper_line, lower_line, recession_patch], loc="upper left")

    ndx_line, = ax2.plot(data.index, data["nasdaq100"], linewidth=1.8, label="Nasdaq 100")
    ma_line, = ax2.plot(data.index, data["ndx_10mma"], linewidth=1.4, label="10MMA")
    restrictive_patch = mpatches.Patch(color="tab:red", alpha=0.08, label=f"FCI ≥ {FCI_UPPER}")
    ax2.set_yscale("log")
    ax2.set_ylabel("Nasdaq 100, log scale")
    ax2.grid(True, alpha=0.3)
    ax2.legend(handles=[ndx_line, ma_line, recession_patch, restrictive_patch], loc="upper left")
    ax2.xaxis.set_major_locator(mdates.YearLocator(base=5))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.xaxis.set_minor_locator(mdates.YearLocator(base=1))

    fig.tight_layout()
    fig.savefig(ASSET_DIR / "fci_vs_nasdaq.png", dpi=160)
    plt.close(fig)


def _plot_strategies(panel, suffix, title, ylabel, filename, log=False, legend_loc="upper left"):
    data = panel[panel["in_sample"]]
    fig, ax = plt.subplots(figsize=(14, 6 if log else 5))
    for key, label in STRATEGIES.items():
        lw = 2.0 if key == "fci_trend" else 1.3
        ax.plot(data.index, data[f"{key}_{suffix}"], label=label, color=STRATEGY_COLORS[key], linewidth=lw)
    if log:
        ax.set_yscale("log")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(True, alpha=0.3)
    ax.legend(loc=legend_loc)
    fig.tight_layout()
    fig.savefig(ASSET_DIR / filename, dpi=160)
    plt.close(fig)


def plot_strategy_equity(panel):
    _plot_strategies(panel, "equity", "Strategy Equity Curve (cash earns T-bills, net of costs)",
                     "Growth of $1, log scale", "strategy_equity_curve.png", log=True)


def plot_drawdown(panel):
    _plot_strategies(panel, "dd", "Drawdown", "Drawdown", "drawdown.png", legend_loc="lower left")


def forward_returns_by_quartile(panel: pd.DataFrame):
    """Note: quartile cut-offs use the full sample and windows overlap, so this
    is descriptive, not a tradable test."""
    data = panel.dropna(subset=["fci", "nasdaq100"]).copy()
    q1, q2, q3 = data["fci"].quantile([0.25, 0.50, 0.75])
    labels = ["Q1 easiest", "Q2", "Q3", "Q4 tightest"]
    data["fci_quartile"] = pd.cut(data["fci"], [-np.inf, q1, q2, q3, np.inf], labels=labels)

    horizons = [1, 3, 6, 12]
    rows = []
    for h in horizons:
        fwd = data["nasdaq100"].shift(-h) / data["nasdaq100"] - 1
        for q in labels:
            sub = fwd[data["fci_quartile"] == q].dropna()
            rows.append({"horizon": f"{h}m", "quartile": q, "obs": len(sub), "avg_return": sub.mean(),
                         "median_return": sub.median(), "hit_rate": (sub > 0).mean()})
    summary = pd.DataFrame(rows)
    summary.to_csv(DATA_DIR / "forward_returns_by_fci_quartile.csv", index=False)

    pivot = summary.pivot(index="quartile", columns="horizon", values="avg_return").loc[labels, ["1m", "3m", "6m", "12m"]]
    fig, ax = plt.subplots(figsize=(11, 6))
    x = np.arange(len(labels))
    width = 0.18
    for i, h in enumerate(["1m", "3m", "6m", "12m"]):
        ax.bar(x + (i - 1.5) * width, pivot[h], width, label=h)
    ax.axhline(0, linewidth=1)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_title("Nasdaq 100 Average Forward Returns by FCI Quartile")
    ax.set_ylabel("Average forward return")
    ax.grid(True, axis="y", alpha=0.3)
    ax.legend(title="Horizon")
    fig.tight_layout()
    fig.savefig(ASSET_DIR / "ndx_forward_returns_by_fci_quartile.png", dpi=160)
    plt.close(fig)
    return summary


def format_pct(x):
    return "n/a" if pd.isna(x) else f"{x:.1%}"


def format_metrics(metrics: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=metrics.index)
    out["Months"] = metrics["months"].map(lambda x: f"{int(x)}")
    out["CAGR"] = metrics["cagr"].map(format_pct)
    out["Vol"] = metrics["vol"].map(format_pct)
    out["Sharpe (xs T-bill)"] = metrics["sharpe"].map(lambda x: "n/a" if pd.isna(x) else f"{x:.2f}")
    out["Max Drawdown"] = metrics["max_drawdown"].map(format_pct)
    out["Time in Market"] = metrics["time_in_market"].map(format_pct)
    out["Switches"] = metrics["switches"].map(lambda x: f"{int(x)}")
    out["Total Return"] = metrics["total_return"].map(format_pct)
    return out


def suite_card(suite: dict) -> str:
    from .votes import SUITE_LABELS, VOTES

    V, E, log, perf, sm = suite["votes"], suite["exposures"], suite["log"], suite["perf"], suite["metrics"]
    ready = E["suite_v1"].dropna()
    if ready.empty:
        return ""
    m = ready.index[-1]
    nxt = (m + pd.offsets.MonthBegin(1)).strftime("%b %Y")

    def vote_cell(k):
        v = V.at[m, k]
        if pd.isna(v):
            return "<td>n/a</td>"
        if VOTES[k]["kind"] == "scaler":
            return f"<td>{v:.2f} <span class='note'>(realised vol {V.at[m, 'realised_vol']:.0%})</span></td>"
        return f"<td class='{'easy' if v == 1 else 'restrictive'}'>{'on' if v == 1 else 'off'}</td>"

    vote_rows = "".join(f"<tr><td>{escape(meta['label'])}</td><td>{meta['family']}</td>{vote_cell(k)}</tr>" for k, meta in VOTES.items())
    exp_rows = "".join(f"<tr><td>{escape(SUITE_LABELS[k])}</td><td>{E.at[m, k]:.0%}</td></tr>"
                       for k in ["live", "suite_v1", "suite_v1_core50", "trend_only"])
    bt = format_metrics(sm).to_html(border=0)

    if log is None or log.empty:
        log_html = "<p class='note'>The shadow log starts with the next build.</p>"
    else:
        perf_html = "<p class='note'>No completed month since inception yet.</p>"
        if perf is not None and not perf.empty:
            cum = {k: (1 + perf[k]).prod() - 1 for k in ["live", "suite_v1", "suite_v1_core50", "trend_only", "buy_hold"]}
            perf_html = ("<table><tr><th>Since inception (" + str(len(perf)) + " month(s))</th><th>Return</th></tr>"
                         + "".join(f"<tr><td>{escape(SUITE_LABELS[k])}</td><td>{v:.1%}</td></tr>" for k, v in cum.items()) + "</table>")
        tail = log.tail(12)[["signal_month", "logged_on", "trend", "fci", "curve", "volscale", "live", "suite_v1", "suite_v1_core50"]]
        log_html = (f"<p class='note'>Forward record started {escape(str(log['signal_month'].iloc[0]))}. Rows are appended monthly and never "
                    f"rewritten (<code>data/shadow_log.csv</code>).</p>" + perf_html + tail.to_html(index=False, border=0))

    return f"""
<div class="card">
    <h2>Suite monitor (shadow tracking): signal {m:%b %Y}, for {nxt}</h2>
    <p class="note">Suite v1 is <b>not</b> the live rule. It is recorded every month to build out-of-sample evidence.
    Exposure is the share of QQQ to hold; the rest sits in cash. Rounded to 10% steps.
    See <code>research/notes/2026-12-16-indicator-suite-batch1.md</code>.</p>
    <h3>Votes</h3>
    <div class="scroll"><table><tr><th>Indicator</th><th>Family</th><th>Reading</th></tr>{vote_rows}</table></div>
    <h3>QQQ exposure</h3>
    <div class="scroll"><table><tr><th>Rule</th><th>Exposure</th></tr>{exp_rows}</table></div>
    <h3>Shadow log</h3>
    {log_html}
    <h3>Backtest of the suites (same sample as the metrics below; in-sample)</h3>
    {bt}
</div>"""


def latest_signal_row(panel: pd.DataFrame) -> pd.Series:
    """Latest month where both FCI and trend readings exist."""
    return panel.dropna(subset=["fci_ok", "trend_ok"]).iloc[-1]


def build_dashboard_html(panel: pd.DataFrame, metrics: pd.DataFrame, last_obs: pd.DataFrame, flags: pd.DataFrame, suite: dict | None = None):
    latest = latest_signal_row(panel)
    prev_fci = panel["fci"].dropna().loc[: latest.name].iloc[-2]
    latest_month = latest.name.strftime("%b %Y")
    fci_ok, trend_ok = bool(latest["fci_ok"]), bool(latest["trend_ok"])
    risk_on = fci_ok and trend_ok
    model_signal = "Nasdaq / Risk-on" if risk_on else "Cash / Defensive"
    next_month = (latest.name + pd.offsets.MonthBegin(1)).strftime("%b %Y")

    comp = flags.loc[latest.name].map(lambda v: "restrictive" if v == 1 else ("easy" if v == 0 else "n/a"))
    comp_rows = "".join(
        f"<tr><td>{escape(k.replace('_', ' '))}</td><td class='{v}'>{v}</td></tr>" for k, v in comp.items()
    )

    freshness = last_obs.copy()
    freshness["code"] = [MAPPING.get(n, "") for n in freshness.index]
    freshness["release_lag_m"] = [RELEASE_LAG_MONTHS.get(n, "-") for n in freshness.index]
    fresh_rows = "".join(
        f"<tr><td>{escape(n)}</td><td>{escape(r.code)}</td>"
        f"<td>{r.last_observation:%Y-%m-%d}</td><td>{r.last_complete_month:%b %Y}</td><td>{r.release_lag_m}</td></tr>"
        for n, r in freshness.iterrows()
    )

    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Insights Dashboard</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 32px; background: #f7f7f7; color: #222; }}
        h1, h2 {{ margin-bottom: 8px; }}
        .card {{ background: white; padding: 18px; margin-bottom: 20px; border-radius: 10px; box-shadow: 0 1px 4px rgba(0,0,0,0.12); overflow-x: auto; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }}
        .metric {{ background: #fafafa; padding: 12px; border-radius: 8px; border: 1px solid #ddd; }}
        .metric-label {{ font-size: 12px; color: #666; }}
        .metric-value {{ font-size: 22px; font-weight: bold; margin-top: 4px; }}
        img {{ width: 100%; max-width: 1200px; border: 1px solid #ddd; border-radius: 6px; background: white; }}
        table {{ border-collapse: collapse; width: 100%; background: white; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: right; white-space: nowrap; }}
        th:first-child, td:first-child {{ text-align: left; }}
        th {{ background: #eee; }}
        .signal {{ color: {"#147a00" if risk_on else "#b00020"}; }}
        .restrictive {{ color: #b00020; }}
        .easy {{ color: #147a00; }}
        .scroll {{ overflow-x: auto; }}
        .two {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 20px; }}
        .note {{ color: #555; font-size: 14px; line-height: 1.5; }}
    </style>
</head>
<body>

<h1>Financial Conditions Index Dashboard</h1>
<p>Last updated: {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}</p>

<div class="card">
    <h2>Current Regime</h2>
    <div class="grid">
        <div class="metric"><div class="metric-label">Signal month (latest complete)</div><div class="metric-value">{latest_month}</div></div>
        <div class="metric"><div class="metric-label">FCI 3m avg</div><div class="metric-value">{latest["fci"]:.2f}</div></div>
        <div class="metric"><div class="metric-label">Previous FCI</div><div class="metric-value">{prev_fci:.2f}</div></div>
        <div class="metric"><div class="metric-label">Nasdaq vs 10MMA</div><div class="metric-value">{"Above" if trend_ok else "Below"}</div></div>
        <div class="metric"><div class="metric-label">Model signal for {next_month}</div><div class="metric-value signal">{model_signal}</div></div>
    </div>
</div>

{suite_card(suite) if suite else ""}

<div class="two">
<div class="card">
    <h2>FCI components ({latest_month})</h2>
    <table><tr><th>Component</th><th>Reading</th></tr>{comp_rows}</table>
</div>
<div class="card">
    <h2>Data freshness</h2>
    <table><tr><th>Series</th><th>FRED</th><th>Last obs</th><th>Last complete month</th><th>Release lag (m)</th></tr>{fresh_rows}</table>
    <p class="note">Incomplete months are dropped. Macro inputs are shifted by their release lag so each
    month's signal only uses data published by that month's end.</p>
</div>
</div>

<div class="card">
    <h2>FCI vs Nasdaq 100</h2>
    <img src="assets/fci_vs_nasdaq.png">
</div>

<div class="card">
    <h2>Strategy Equity Curve</h2>
    <img src="assets/strategy_equity_curve.png">
</div>

<div class="card">
    <h2>Drawdown</h2>
    <img src="assets/drawdown.png">
</div>

<div class="card">
    <h2>Nasdaq Forward Returns by FCI Quartile</h2>
    <img src="assets/ndx_forward_returns_by_fci_quartile.png">
    <p class="note">Descriptive only: quartile cut-offs use the full sample and the forward windows overlap.</p>
</div>

<div class="card">
    <h2>Backtest Metrics</h2>
    {format_metrics(metrics).to_html(index=True, border=0)}
    <p class="note">Signal at month-end, position held the following month. Out-of-market months earn
    3-month T-bills (TB3MS). Costs {COST_PER_TURNOVER:.2%} per switch. Nasdaq 100 is a price index
    (dividends excluded), which understates buy-and-hold by roughly the dividend yield.
    Revisions to macro data are not modelled (latest vintages are used).
    See <code>research/notes/2026-12-16-baseline-audit.md</code> in the repo.</p>
</div>

</body>
</html>
"""
    (OUTPUT_DIR / "index.html").write_text(html, encoding="utf-8")
