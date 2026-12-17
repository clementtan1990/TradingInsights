"""Second model: tactical allocation for VWRA (Vanguard FTSE All-World UCITS ETF).

Research: research/notes/2026-12-17-vwra-tactical-model.md

Live VWRA rule: hold VWRA while the MSCI ACWI index is above its 10-month average,
otherwise the high-interest cash account (modelled as T-bills). On global equities the
10-month trend beat every richer combination out of sample, so the rule stays this simple.

Shown alongside (not the live rule):
- Live rule + 50% core: always holds half, trend moves the other half.
- Suite v1 (global, shadow): the QQQ suite with unchanged parameters, mean(FCI, trend,
  curve) x vol scaler, recorded forward to see whether it earns a place.

The forward record docs/data/shadow_log_vwra.csv is append-only, like the QQQ log.
"""
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import numpy as np
import pandas as pd

from .backtest import calc_metrics, run_overlay
from .config import (COST_PER_TURNOVER, DATA_DIR, FCI_UPPER, OUTPUT_DIR, TREND_MA_MONTHS, VOL_TARGET,
                     VWRA_BACKTEST_START, VWRA_CORE, VWRA_INDEX, VWRA_TICKER)
from .data import realised_vol_monthly, to_month_end
from .votes import round_step

KEYS = ["buy_hold", "live", "live_core50", "suite_v1"]
LABELS = {
    "buy_hold": "Buy & Hold VWRA",
    "live": "VWRA Rule: Global Trend",
    "live_core50": "VWRA Rule + 50% Core",
    "suite_v1": "Suite v1 Global (Shadow)",
}
NAMES = {"live": "VWRA Rule", "live_core50": "VWRA Rule + 50% Core", "suite_v1": "Suite v1 Global",
         "buy_hold": "Buy & Hold"}
LOG_COLUMNS = ["signal_month", "logged_on", "trend", "fci", "curve", "volscale", "realised_vol", "acwi_close",
               "acwi_10mma", "live", "live_core50", "suite_v1"]


# ---------------------------------------------------------------- model
def compute(acwi_daily: pd.Series, fred_panel: pd.DataFrame, fci: pd.Series, today: pd.Timestamp):
    """Monthly votes and exposures. Every input is known at the month-end it is dated."""
    px = to_month_end(acwi_daily, today)
    ma = px.rolling(TREND_MA_MONTHS, min_periods=TREND_MA_MONTHS).mean()
    rv = realised_vol_monthly(acwi_daily, today)
    idx = px.index
    spread = (fred_panel["gs10"] - fred_panel["tbill_3m"]).reindex(idx)
    f = fci.reindex(idx)
    V = pd.DataFrame({
        "trend": (px > ma).astype(float).where(ma.notna()),
        "fci": (f < FCI_UPPER).astype(float).where(f.notna()),
        "curve": (spread > 0).astype(float).where(spread.notna()),
        "volscale": (VOL_TARGET / rv.reindex(idx)).clip(upper=1.0),
        "realised_vol": rv.reindex(idx),
        "acwi": px, "acwi_10mma": ma,
    })
    E = pd.DataFrame({
        "buy_hold": pd.Series(1.0, index=idx),
        "live": V["trend"],
        "live_core50": VWRA_CORE + (1 - VWRA_CORE) * V["trend"],
        "suite_v1": round_step((V["fci"] + V["trend"] + V["curve"]) / 3 * V["volscale"]),
    })
    return V, E


def backtest(V: pd.DataFrame, E: pd.DataFrame, cash_ret: pd.Series):
    """Monthly returns of each rule on the common sample (index price returns, T-bill cash, costs)."""
    r = V["acwi"].pct_change(fill_method=None)
    c = cash_ret.reindex(V.index)
    R = {k: run_overlay(E[k], r, c, cost=0 if k == "buy_hold" else COST_PER_TURNOVER) for k in KEYS}
    rets = pd.DataFrame({k: v["ret"] for k, v in R.items()})
    pos = pd.DataFrame({k: v["position"] for k, v in R.items()})
    ok = rets.notna().all(axis=1) & c.notna() & (rets.index >= VWRA_BACKTEST_START)
    return rets[ok], pos[ok], c[ok]


def metrics(rets, pos, cash, periods=(("Full", None, None), ("1988-2004", None, "2004-12"), ("2005-Now", "2005-01", None))):
    out = {}
    for name, a, b in periods:
        sl = slice(a, b)
        for k in KEYS:
            out[(name, LABELS[k])] = calc_metrics(rets[k].loc[sl], cash.loc[sl], pos[k].loc[sl])
    return pd.DataFrame(out).T


# ---------------------------------------------------------------- forward record
def append_log(path: Path, V: pd.DataFrame, E: pd.DataFrame, logged_on: pd.Timestamp) -> pd.DataFrame:
    """Append signal months newer than the last logged one; never rewrite existing rows.
    The first build logs only the latest ready month."""
    path = Path(path)
    log = pd.read_csv(path, dtype={"signal_month": str, "logged_on": str}) if path.exists() else pd.DataFrame(columns=LOG_COLUMNS)
    ready = V[["trend", "fci", "curve", "volscale"]].notna().all(axis=1) & E["suite_v1"].notna()
    months = list(V.index[ready])
    if not months:
        return log
    if log.empty:
        new = months[-1:]
    else:
        last = pd.Period(log["signal_month"].iloc[-1], "M")
        new = [m for m in months if m.to_period("M") > last]
    rows = [{
        "signal_month": m.strftime("%Y-%m"), "logged_on": logged_on.strftime("%Y-%m-%d"),
        "trend": V.at[m, "trend"], "fci": V.at[m, "fci"], "curve": V.at[m, "curve"],
        "volscale": round(float(V.at[m, "volscale"]), 4), "realised_vol": round(float(V.at[m, "realised_vol"]), 4),
        "acwi_close": round(float(V.at[m, "acwi"]), 2), "acwi_10mma": round(float(V.at[m, "acwi_10mma"]), 2),
        **{k: round(float(E.at[m, k]), 4) for k in ["live", "live_core50", "suite_v1"]},
    } for m in new]
    if rows:
        log = pd.concat([log, pd.DataFrame(rows, columns=LOG_COLUMNS)], ignore_index=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        log.to_csv(path, index=False)
    return log


def forward_performance(log: pd.DataFrame, asset_ret: pd.Series, cash_ret: pd.Series) -> pd.DataFrame:
    """Realised return of each logged exposure over the month after the signal, using VWRA itself."""
    rows = []
    for _, r in log.iterrows():
        nxt = (pd.Period(r["signal_month"], "M") + 1).to_timestamp()
        a, c = asset_ret.get(nxt, np.nan), cash_ret.get(nxt, np.nan)
        if pd.isna(a) or pd.isna(c):
            continue
        row = {"held_month": nxt.strftime("%Y-%m"), "buy_hold": float(a)}
        for k in ["live", "live_core50", "suite_v1"]:
            row[k] = float(r[k]) * a + (1 - float(r[k])) * c
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- page
def _metric_table(M: pd.DataFrame) -> str:
    from .report import format_metrics
    blocks = []
    for per in M.index.get_level_values(0).unique():
        t = format_metrics(M.loc[per]).to_html(border=0)
        blocks.append(f"<h3>{escape(per)}</h3>{t}")
    return "".join(blocks)


def build_page(V, E, M, log, perf, perf_chart: bool, vwra_last: tuple | None, error: str | None = None):
    from .report import nav, page_css

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if error:
        body = f"""<div class="card"><h2>Data Unavailable</h2><p class="note">The VWRA model could not be
        built this month: {escape(error)}. The QQQ dashboard is unaffected; the next build will retry.</p></div>"""
        risk_on = False
    else:
        ready = E["suite_v1"].dropna().index.intersection(V["trend"].dropna().index)
        m = ready[-1]
        nxt = (m + pd.offsets.MonthBegin(1)).strftime("%b %Y")
        risk_on = V.at[m, "trend"] == 1
        signal = "VWRA / Risk-on" if risk_on else "Cash / Defensive"
        gap = V.at[m, "acwi"] / V.at[m, "acwi_10mma"] - 1
        vw = f"{vwra_last[1]:,.2f} ({vwra_last[0]:%d %b})" if vwra_last else "n/a"

        def onoff(v):
            return "<td>n/a</td>" if pd.isna(v) else f"<td class='{'easy' if v == 1 else 'restrictive'}'>{'On' if v == 1 else 'Off'}</td>"

        votes = (f"<tr><td>MSCI ACWI Above Its {TREND_MA_MONTHS}-Month Average (Live Rule)</td><td>Price</td>{onoff(V.at[m, 'trend'])}</tr>"
                 f"<tr><td>Paulsen FCI (3m Avg) Below {FCI_UPPER}</td><td>Policy</td>{onoff(V.at[m, 'fci'])}</tr>"
                 f"<tr><td>Yield Curve 10y-3m Positive</td><td>Rates</td>{onoff(V.at[m, 'curve'])}</tr>"
                 f"<tr><td>Vol Scaler: Min(1, {VOL_TARGET:.0%} / ACWI Realised Vol)</td><td>Volatility</td>"
                 f"<td>{V.at[m, 'volscale']:.2f} <span class='note'>(Realised Vol {V.at[m, 'realised_vol']:.0%})</span></td></tr>")
        exp = "".join(f"<tr><td>{escape(LABELS[k])}</td><td>{E.at[m, k]:.0%}</td></tr>" for k in ["live", "live_core50", "suite_v1"])
        if perf is not None and not perf.empty:
            cum = {k: (1 + perf[k]).prod() - 1 for k in ["live", "live_core50", "suite_v1", "buy_hold"]}
            perf_html = (f"<table><tr><th>Since Inception ({len(perf)} Month(s))</th><th>Return</th></tr>"
                         + "".join(f"<tr><td>{escape(LABELS[k])}</td><td>{v:.1%}</td></tr>" for k, v in cum.items()) + "</table>")
        else:
            perf_html = "<p class='note'>No completed month since inception yet.</p>"
        if perf_chart:
            perf_html += "<img src='assets/vwra_shadow_performance.png' alt='VWRA forward record'>"
        headers = {"signal_month": "Signal Month", "logged_on": "Logged On", "trend": "Trend", "fci": "FCI",
                   "curve": "Curve", "volscale": "Vol Scaler", "live": "VWRA Rule", "live_core50": "Rule + 50% Core",
                   "suite_v1": "Suite v1 Global"}
        log_html = ("<p class='note'>The log starts with the next build.</p>" if log.empty else
                    f"<p class='note'>Forward record started {escape(str(log['signal_month'].iloc[0]))}. Rows are appended "
                    f"monthly and never rewritten (<code>data/shadow_log_vwra.csv</code>). Returns use VWRA's own "
                    f"price (dividends reinvested).</p>" + perf_html
                    + log.tail(12)[list(headers)].rename(columns=headers).to_html(index=False, border=0))

        body = f"""
<div class="card">
    <h2>Current Regime</h2>
    <div class="grid">
        <div class="metric"><div class="metric-label">Signal Month (Latest Complete)</div><div class="metric-value">{m:%b %Y}</div></div>
        <div class="metric"><div class="metric-label">MSCI ACWI vs 10-Month Avg</div><div class="metric-value">{gap:+.1%}</div></div>
        <div class="metric"><div class="metric-label">VWRA Last Price (USD)</div><div class="metric-value">{vw}</div></div>
        <div class="metric"><div class="metric-label">VWRA Rule For {nxt}</div><div class="metric-value signal">{signal}</div></div>
    </div>
</div>

<div class="card">
    <h2>Model: Signal {m:%b %Y}, For {nxt}</h2>
    <p class="note">The VWRA rule is the 10-month trend on the MSCI ACWI index (VWRA tracks the near-identical FTSE
    All-World). On global equities the trend filter alone beat every richer combination out of sample, so the
    other readings are shown for context and the global suite is recorded forward only. Risk-off money sits in the
    high-interest cash account. See <code>research/notes/2026-12-17-vwra-tactical-model.md</code>.</p>
    <h3>Votes</h3>
    <div class="scroll"><table><tr><th>Indicator</th><th>Family</th><th>Reading</th></tr>{votes}</table></div>
    <h3>VWRA Exposure</h3>
    <div class="scroll"><table><tr><th>Rule</th><th>Exposure</th></tr>{exp}</table></div>
    <h3>Forward Record</h3>
    {log_html}
</div>

<div class="card">
    <h2>Votes And Exposure Over Time</h2>
    <img src="assets/vwra_vote_heatmap.png" alt="Votes over the last 24 months">
    <img src="assets/vwra_exposure_history.png" alt="VWRA exposure by rule, last 10 years">
    <p class="note">Each column is a signal month; the exposure it sets is held the following month.</p>
</div>

<div class="card">
    <h2>Last 3 Years</h2>
    <img src="assets/vwra_recent.png" alt="MSCI ACWI and its 10-month average, last 3 years">
</div>

<div class="card">
    <h2>Strategy Equity Curve</h2>
    <img src="assets/vwra_equity.png" alt="Growth of $1 by rule and relative to buy and hold">
    <p class="note">MSCI ACWI price index (no dividends, so buy-and-hold is understated by roughly 2% a year)
    from 1988; cash earns 3-month T-bills; costs {COST_PER_TURNOVER:.2%} per switch. In-sample except that the
    rule's parameters were set on the Nasdaq-100 work and not re-tuned here.</p>
</div>

<div class="card">
    <h2>Drawdown</h2>
    <img src="assets/vwra_drawdown.png" alt="Drawdown by rule">
</div>

<div class="card">
    <h2>Vote Track Record</h2>
    <img src="assets/vwra_track_record.png" alt="Chance of a 20% fall by vote, and episode coverage">
    <p class="note">Top: how often a 20%+ MSCI ACWI fall followed within 12 months when each vote was on versus off
    (month-end closes). Bottom: whether the vote turned off at the peak or within 3 months after it. Hindsight
    evaluation, not a signal.</p>
</div>

<div class="card">
    <h2>Backtest Metrics</h2>
    {_metric_table(M)}
    <p class="note">Signal at month-end, position held the following month. VWRA itself only exists since July 2019;
    its monthly returns track the MSCI ACWI index with a correlation of 0.99.</p>
</div>
"""
    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>VWRA Tactical Dashboard</title>
    <style>{page_css(bool(risk_on))}</style>
</head>
<body>
<h1>VWRA Tactical Allocation Dashboard</h1>
{nav("vwra.html")}
<p>Last Updated: {updated}</p>
{body}
</body>
</html>
"""
    (OUTPUT_DIR / "vwra.html").write_text(html, encoding="utf-8")


# ---------------------------------------------------------------- orchestration
def build(fred_panel: pd.DataFrame, fci: pd.Series, today: pd.Timestamp, fetch=None):
    """Build the VWRA model, forward log, charts and page. Never raises: a data failure
    writes a notice page so the QQQ dashboard still publishes."""
    from . import charts
    from .data import fetch_yahoo_daily

    fetch = fetch or fetch_yahoo_daily
    try:
        acwi = fetch(VWRA_INDEX)
    except Exception as e:  # noqa: BLE001
        build_page(None, None, None, None, None, False, None, error=f"index download failed ({type(e).__name__})")
        print(f"VWRA model skipped: {e}")
        return None
    try:
        vwra = fetch(VWRA_TICKER, adjusted=True)
    except Exception as e:  # noqa: BLE001
        print(f"VWRA price download failed, forward record uses the index: {e}")
        vwra = None

    V, E = compute(acwi, fred_panel, fci, today)
    cash = fred_panel["tbill_3m"] / 100 / 12
    rets, pos, c = backtest(V, E, cash)
    M = metrics(rets, pos, c)
    log = append_log(DATA_DIR / "shadow_log_vwra.csv", V, E, today)
    asset_ret = (to_month_end(vwra, today) if vwra is not None else V["acwi"]).pct_change(fill_method=None)
    perf = forward_performance(log, asset_ret, cash)

    # charts
    panel = pd.DataFrame({"acwi": V["acwi"], "acwi_10mma": V["acwi_10mma"], "cash_signal": V["trend"]})
    charts.plot_recent(panel, px_col="acwi", ma_col="acwi_10mma", cash_col="cash_signal", label="MSCI ACWI",
                       fci_panel=False, fname="vwra_recent.png")
    charts.plot_equity(rets[KEYS], fname="vwra_equity.png", names=NAMES)
    charts.plot_drawdown(rets, keys=("buy_hold", "live", "live_core50", "suite_v1"), fname="vwra_drawdown.png", names=NAMES)
    charts.plot_exposure_history(E, keys=("live", "live_core50", "suite_v1"), asset="VWRA",
                                 fname="vwra_exposure_history.png", names=NAMES)
    charts.plot_vote_heatmap(V, E, rows=[("trend", "Trend (ACWI vs 10m Avg)"), ("fci", "FCI Below 6"),
                                         ("curve", "Yield Curve Positive")],
                             extra=[("volscale", "Vol Scaler", lambda v: f"{v:.2f}"),
                                    ("live", "VWRA Rule Exposure", lambda v: f"{v:.0%}"),
                                    ("suite_v1", "Suite v1 Global", lambda v: f"{v:.0%}")],
                             fname="vwra_vote_heatmap.png")
    tests = {"Trend": V["trend"], "FCI": V["fci"], "Yield Curve": V["curve"],
             "Low Vol (Scaler = 1)": (V["volscale"] >= 1).astype(float).where(V["volscale"].notna()),
             "Suite v1 Global >= 50%": (E["suite_v1"] >= 0.5).astype(float).where(E["suite_v1"].notna())}
    stats, base, cov = charts.track_record(V["acwi"], tests, start=VWRA_BACKTEST_START)
    charts.plot_vote_track_record(stats, base, cov, label="MSCI ACWI", since="1988", fname="vwra_track_record.png")
    perf_chart = charts.plot_shadow_performance(perf, keys=("buy_hold", "live", "live_core50", "suite_v1"),
                                                fname="vwra_shadow_performance.png", names=NAMES)

    V.join(E.add_prefix("exp_")).to_csv(DATA_DIR / "vwra_votes_and_exposures.csv")
    M.to_csv(DATA_DIR / "vwra_backtest_metrics.csv")
    vwra_last = (vwra.index[-1], float(vwra.iloc[-1])) if vwra is not None and len(vwra) else None
    build_page(V, E, M, log, perf, perf_chart, vwra_last)
    m = E["suite_v1"].dropna().index[-1]
    print(f"VWRA ({m:%Y-%m}): trend {V.at[m, 'trend']:.0f}, rule {E.at[m, 'live']:.0%}, "
          f"rule+core {E.at[m, 'live_core50']:.0%}, suite v1 global {E.at[m, 'suite_v1']:.0%}; log {len(log)} row(s)")
    return dict(votes=V, exposures=E, metrics=M, log=log, perf=perf)
