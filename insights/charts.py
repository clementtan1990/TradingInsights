"""Dashboard charts (static PNGs).

Colour follows the strategy everywhere (validated colour-blind-safe set; lines are
also labelled at their right end, so identity never relies on colour alone).
Charts are drawn at a moderate width so they stay readable on a phone.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.patches as mpatches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .backtest import run_overlay  # noqa: E402
from .config import ASSET_DIR, COST_PER_TURNOVER, FCI_LOWER, FCI_UPPER  # noqa: E402

# Validated categorical slots (blue, orange, aqua, violet, magenta) plus a neutral grey for buy & hold.
COLORS = {
    "buy_hold": "#8a8a8a",
    "trend": "#f47230",
    "live": "#257de0",
    "suite_v1": "#00b894",
    "suite_v1_core50": "#6a4ce2",
    "live_core50": "#6a4ce2",
    "suite_v2": "#d6336c",
    "trend_only": "#f47230",
}
NAMES = {
    "buy_hold": "Buy & Hold",
    "trend": "Trend Only",
    "live": "Retired Rule (FCI And Trend)",
    "suite_v1": "Suite v1",
    "suite_v1_core50": "Suite v1 + 50% Core",
    "live_core50": "Live Rule + 50% Core",
    "suite_v2": "Suite v2 (Live)",
    "trend_only": "Trend Only",
}
DASHED = ("suite_v1_core50", "live_core50")


def _nm(k, names=None):
    return (names or {}).get(k, NAMES.get(k, k))
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
ON, OFF = "#257de0", "#f47230"
OUT_SHADE = "#f47230"  # months the live rule (suite v2) held less than 100% QQQ
REC_SHADE = "#9a9a9a"
SPLIT = pd.Timestamp("2005-01-01")  # sub-period split used in the research

plt.rcParams.update({
    "font.size": 11, "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "legend.frameon": False, "figure.dpi": 100,
})

pct = mticker.PercentFormatter(1.0, decimals=0)
plain = mticker.FuncFormatter(lambda x, _: f"{x:,.0f}")
dollars = mticker.FuncFormatter(lambda x, _: f"${x:,.0f}" if x >= 1 else f"${x:.1f}")


def _save(fig, name):
    fig.tight_layout()
    fig.savefig(ASSET_DIR / name, dpi=160)
    plt.close(fig)


def _shade(ax, flag: pd.Series, color, alpha, label=None):
    flag = flag.fillna(False).astype(bool)
    runs, start = [], None
    for date, v in flag.items():
        if v and start is None:
            start = date
        elif not v and start is not None:
            runs.append((start, date)); start = None
    if start is not None:
        runs.append((start, flag.index[-1] + pd.offsets.MonthBegin(1)))
    for a, b in runs:
        ax.axvspan(a, b, color=color, alpha=alpha, linewidth=0)
    return mpatches.Patch(color=color, alpha=alpha, label=label) if label else None


def _shade_exposure(ax, exposure: pd.Series, index, label=None):
    """Shade each month by how much of the position the live rule kept out of QQQ (darker = less QQQ)."""
    e = exposure.reindex(index)
    for date, v in e.items():
        if pd.notna(v) and v < 1:
            ax.axvspan(date, date + pd.offsets.MonthBegin(1), color=OUT_SHADE, alpha=0.30 * (1 - v), linewidth=0)
    return mpatches.Patch(color=OUT_SHADE, alpha=0.2, label=label) if label else None


def _years(ax, base=5):
    ax.xaxis.set_major_locator(mdates.YearLocator(base=base))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def _end_labels(ax, series: dict, fmt=lambda v: "", min_gap=None, names=None):
    """Label each line at its right end, nudged apart so labels don't collide."""
    pts = [(k, s.dropna()) for k, s in series.items() if s.dropna().size]
    if not pts:
        return
    log = ax.get_yscale() == "log"
    tr = (lambda v: np.log10(v)) if log else (lambda v: v)
    inv = (lambda v: 10 ** v) if log else (lambda v: v)
    lo, hi = (tr(x) for x in ax.get_ylim())
    gap = min_gap if min_gap is not None else (hi - lo) * 0.06
    items = sorted(((tr(s.iloc[-1]), k, s) for k, s in pts), key=lambda t: t[0])
    placed = []
    for y, k, s in items:
        y_adj = max(y, placed[-1] + gap) if placed else y
        placed.append(y_adj)
        ax.annotate(f"{_nm(k, names)} {fmt(s.iloc[-1])}".strip(), xy=(s.index[-1], s.iloc[-1]),
                    xytext=(s.index[-1] + pd.DateOffset(months=4), inv(y_adj)), color=INK, fontsize=9.5,
                    va="center", annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color=COLORS.get(k, INK2), lw=0.8))


# ---------------------------------------------------------------- strategy returns
def strategy_returns(panel: pd.DataFrame, exposures: pd.DataFrame) -> pd.DataFrame:
    """Monthly returns of the five displayed strategies on the common in-sample months."""
    mask = panel["in_sample"]
    out = {
        "buy_hold": panel["buy_hold_ret"],
        "trend": panel["trend_ret"],
    }
    for k in ("suite_v2",):
        if k not in exposures or exposures[k].isna().all():
            continue
        out[k] = run_overlay(exposures[k], panel["ndx_ret"], panel["cash_ret"], cost=COST_PER_TURNOVER)["ret"]
    R = pd.DataFrame(out).where(mask, np.nan)
    return R.loc[R.notna().all(axis=1)]


def equity_and_drawdown(R: pd.DataFrame):
    eq = (1 + R).cumprod()
    return eq, eq / eq.cummax() - 1


# ---------------------------------------------------------------- 1. recent view
def plot_recent(panel: pd.DataFrame, exposure: pd.Series | None = None, months: int = 36, px_col="nasdaq100",
                ma_col="ndx_10mma", label="Nasdaq 100", fci_panel=True, fname="recent.png"):
    d = panel.dropna(subset=[px_col]).iloc[-months:]
    if fci_panel:
        fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 6.2), sharex=True, gridspec_kw={"height_ratios": [1.4, 1]})
    else:
        fig, a1 = plt.subplots(figsize=(10, 4.4))
    exp = exposure if exposure is not None else panel["fci_trend_signal"]
    out = _shade_exposure(a1, exp, d.index, "Suite v2 Below 100% (Darker = Less QQQ)")
    a1.plot(d.index, d[px_col], color=INK, lw=2, label=label)
    a1.plot(d.index, d[ma_col], color=COLORS["trend"], lw=2, ls="--", label="10-Month Average")
    last = d.index[-1]
    a1.scatter([last], [d[px_col].iloc[-1]], s=40, color=INK, zorder=5)
    a1.annotate(f"{d[px_col].iloc[-1]:,.0f}", (last, d[px_col].iloc[-1]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=10, color=INK)
    a1.yaxis.set_major_formatter(plain)
    a1.set_title(f"Last {months // 12} Years: {label}" + (" And The FCI" if fci_panel else "") + " (Month-End)")
    h, _ = a1.get_legend_handles_labels()
    a1.legend(handles=h + [out], loc="upper left", fontsize=9.5)
    if not fci_panel:
        a1.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
        a1.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
        _save(fig, fname)
        return

    _shade_exposure(a2, exp, d.index)
    f = d["fci"].dropna()
    a2.plot(f.index, f, color=COLORS["live"], lw=2)
    a2.axhline(FCI_UPPER, color=INK2, lw=1.2, ls="--")
    a2.annotate(f"Restrictive At {FCI_UPPER}+", (f.index[0], FCI_UPPER), xytext=(2, 4), textcoords="offset points",
                fontsize=9, color=INK2)
    a2.scatter([f.index[-1]], [f.iloc[-1]], s=40, color=COLORS["live"], zorder=5)
    a2.annotate(f"{f.iloc[-1]:.2f}", (f.index[-1], f.iloc[-1]), xytext=(6, 0), textcoords="offset points",
                va="center", fontsize=10, color=INK)
    a2.set_ylim(-0.3, 8.3)
    a2.set_ylabel("FCI (0-8)")
    a2.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    _save(fig, fname)


# ---------------------------------------------------------------- 2. full-history FCI vs Nasdaq
def plot_fci_vs_nasdaq(panel: pd.DataFrame, exposure: pd.Series | None = None):
    d = panel.dropna(subset=["fci", "nasdaq100", "ndx_10mma"])
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 6.8), sharex=True, gridspec_kw={"height_ratios": [1, 1.3]})
    rec = _shade(a1, d["recessions"] == 1, REC_SHADE, 0.25, "NBER Recession")
    a1.plot(d.index, d["fci"], color=COLORS["live"], lw=1.6, label="FCI, 3-Month Average")
    a1.axhline(FCI_UPPER, color=INK2, lw=1.2, ls="--", label=f"Restrictive Threshold ({FCI_UPPER})")
    a1.scatter([d.index[-1]], [d["fci"].iloc[-1]], s=36, color=COLORS["live"], zorder=5)
    a1.annotate(f"{d['fci'].iloc[-1]:.2f}", (d.index[-1], d["fci"].iloc[-1]), xytext=(5, 6),
                textcoords="offset points", fontsize=10, color=INK)
    a1.set_ylim(-0.3, 8.3)
    a1.set_ylabel("FCI (0-8)")
    a1.set_title("Financial Conditions Index And Nasdaq 100 Since 1986")
    h, _ = a1.get_legend_handles_labels()
    a1.legend(handles=h + [rec], loc="upper left", fontsize=9, ncol=3)

    _shade(a2, d["recessions"] == 1, REC_SHADE, 0.25)
    cash = _shade_exposure(a2, exposure if exposure is not None else panel["fci_trend_signal"], d.index,
                           "Suite v2 Below 100% (Darker = Less QQQ)")
    a2.plot(d.index, d["nasdaq100"], color=INK, lw=1.6, label="Nasdaq 100")
    a2.plot(d.index, d["ndx_10mma"], color=COLORS["trend"], lw=1.4, label="10-Month Average")
    a2.set_yscale("log")
    a2.yaxis.set_major_locator(mticker.LogLocator(base=10, subs=(1.0, 3.0)))
    a2.yaxis.set_major_formatter(plain)
    a2.yaxis.set_minor_formatter(mticker.NullFormatter())
    a2.set_ylabel("Nasdaq 100 (Log Scale)")
    h, _ = a2.get_legend_handles_labels()
    a2.legend(handles=h + [cash, rec], loc="upper left", fontsize=9)
    _years(a2)
    _save(fig, "fci_vs_nasdaq.png")


# ---------------------------------------------------------------- 2b. FCI history since 1970 (Paulsen's chart 2)
def plot_fci_history(fci: pd.Series, recessions: pd.Series, lower=FCI_LOWER, upper=FCI_UPPER,
                     fname="fci_history.png"):
    """The FCI from 1970 with recessions and the quartile lines, laid out like Paulsen's own chart."""
    f = fci.dropna().loc["1970":]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    rec = _shade(ax, recessions.reindex(f.index) == 1, REC_SHADE, 0.35, "NBER Recession")
    ax.plot(f.index, f, color=COLORS["live"], lw=1.4, label="FCI, 3-Month Average")
    ax.axhline(upper, color=INK2, lw=1.1, ls="--", label=f"Restrictive ({upper}+)")
    ax.axhline(lower, color=INK2, lw=1.1, ls=":", label=f"Easy ({lower} Or Less)")
    ax.scatter([f.index[-1]], [f.iloc[-1]], s=30, color=COLORS["live"], zorder=5)
    ax.annotate(f"{f.iloc[-1]:.2f}", (f.index[-1], f.iloc[-1]), xytext=(5, 6), textcoords="offset points",
                fontsize=10, color=INK)
    ax.set_ylim(-0.3, 8.6)
    ax.set_ylabel("Restrictive Components (0-8)")
    ax.set_title(f"Financial Conditions Index Since {f.index[0]:%Y}")
    h, _ = ax.get_legend_handles_labels()
    ax.legend(handles=h + [rec], loc="upper center", fontsize=9, ncol=4, bbox_to_anchor=(0.5, -0.08), frameon=False)
    _years(ax)
    _save(fig, fname)


# ---------------------------------------------------------------- 3. equity + relative
def plot_equity(R: pd.DataFrame, fname="strategy_equity_curve.png", names=None):
    eq, _ = equity_and_drawdown(R)
    rel = eq.div(eq["buy_hold"], axis=0)
    keys = list(R.columns)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 7.4), sharex=True, gridspec_kw={"height_ratios": [1.5, 1]})
    for k in keys:
        a1.plot(eq.index, eq[k], color=COLORS[k], lw=2.2 if k in ("live", "suite_v1", "suite_v2") else 1.5,
                ls="--" if k in DASHED else "-", label=_nm(k, names))
    a1.set_yscale("log")
    a1.yaxis.set_major_formatter(dollars)
    a1.yaxis.set_minor_formatter(mticker.NullFormatter())
    a1.set_ylabel("Growth Of $1 (Log Scale)")
    a1.set_title("Growth Of $1, In-Sample Backtest (After Costs)", pad=12)
    a1.legend(loc="upper left", fontsize=9.5)
    lo, hi = a1.get_ylim()
    a1.set_ylim(lo, hi * 2.5)
    _end_labels(a1, {k: eq[k] for k in keys}, fmt=lambda v: f"${v:,.0f}", names=names)

    for k in keys:
        if k != "buy_hold":
            a2.plot(rel.index, rel[k], color=COLORS[k], lw=1.8 if k in ("live", "suite_v1", "suite_v2") else 1.3,
                    ls="--" if k in DASHED else "-")
    a2.axhline(1, color=COLORS["buy_hold"], lw=1.2)
    a2.set_yscale("log")
    a2.yaxis.set_major_locator(mticker.FixedLocator([0.25, 0.5, 1, 2, 4]))
    a2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:g}x"))
    a2.yaxis.set_minor_formatter(mticker.NullFormatter())
    a2.set_ylabel("Value vs Buy & Hold")
    a2.set_title("Relative To Buy & Hold (Rising = Ahead)", fontsize=11.5)
    _end_labels(a2, {k: rel[k] for k in keys if k != "buy_hold"}, fmt=lambda v: f"{v:.2f}x", names=names)
    for ax in (a1, a2):
        ax.axvline(SPLIT, color=INK2, lw=1, ls=":")
    a1.annotate("2005 Split Used In Research", (SPLIT, a1.get_ylim()[1]), xytext=(4, -14),
                textcoords="offset points", fontsize=9, color=INK2)
    _years(a2)
    fig.tight_layout(rect=(0, 0, 0.80, 1))
    fig.savefig(ASSET_DIR / fname, dpi=160)
    plt.close(fig)


# ---------------------------------------------------------------- 4. drawdown small multiples
def plot_drawdown(R: pd.DataFrame, keys=("buy_hold", "trend", "suite_v2"), fname="drawdown.png", names=None):
    _, dd = equity_and_drawdown(R)
    keys = [k for k in keys if k in dd]
    fig, axes = plt.subplots(len(keys), 1, figsize=(10, 2 * len(keys)), sharex=True, sharey=True)
    for ax, k in zip(axes, keys):
        s = dd[k]
        ax.fill_between(s.index, s, 0, color=COLORS[k], alpha=0.25, lw=0)
        ax.plot(s.index, s, color=COLORS[k], lw=1.4)
        w = s.idxmin()
        ax.scatter([w], [s[w]], s=24, color=COLORS[k], zorder=5)
        ax.annotate(f"Worst {s[w]:.0%} ({w:%b %Y})", (w, s[w]), xytext=(8, 2), textcoords="offset points",
                    fontsize=9.5, color=INK, va="bottom")
        ax.set_title(_nm(k, names), fontsize=11, loc="left")
        ax.yaxis.set_major_formatter(pct)
        ax.set_ylim(-0.9, 0.05)
        ax.yaxis.set_major_locator(mticker.MultipleLocator(0.25))
    fig.suptitle("Drawdown From Previous Peak (In-Sample Backtest)", x=0.01, ha="left", fontsize=13, fontweight="bold")
    _years(axes[-1])
    _save(fig, fname)


# ---------------------------------------------------------------- 5. exposure history
def plot_exposure_history(exposures: pd.DataFrame, years: int = 10, keys=("suite_v2",),
                          asset="QQQ", fname="exposure_history.png", names=None):
    keys = [k for k in keys if k in exposures and exposures[k].notna().any()]
    E = exposures.dropna(subset=list(keys))
    E = E[E.index >= E.index[-1] - pd.DateOffset(years=years)]
    # exposure decided at month-end t is held in t+1: plot as a step over the holding month
    fig, ax = plt.subplots(figsize=(10, 4.2))
    # extend the last row to the end of its holding month so the current exposure is visible
    E = pd.concat([E, E.iloc[[-1]].set_axis([E.index[-1] + pd.offsets.MonthBegin(1)])])
    for k in keys:
        ax.step(E.index + pd.offsets.MonthBegin(1), E[k], where="post", color=COLORS[k],
                lw=2.2 if k not in DASHED else 1.6, ls="--" if k in DASHED else "-", label=_nm(k, names))
    ax.yaxis.set_major_formatter(pct)
    ax.set_ylim(-0.04, 1.08)
    ax.set_ylabel(f"Share Of {asset} Target Held")
    ax.set_title(f"{asset} Exposure By Rule, Last {years} Years (Held The Month After Each Signal)", pad=30)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=9.5, ncol=3)
    _years(ax, base=1)
    _save(fig, fname)


# ---------------------------------------------------------------- 6. vote heatmap
def plot_vote_heatmap(votes: pd.DataFrame, exposures: pd.DataFrame, months: int = 24, rows=None, extra=None,
                      fname="vote_heatmap.png"):
    V = votes.dropna(subset=["trend", "fci", "curve", "volscale"]).iloc[-months:]
    E = exposures.reindex(V.index)
    rows = rows or [("trend", "Trend (Nasdaq vs 10m Avg)"), ("fci", "FCI Below 6"), ("real_rate", "Real Rate Below 2%"),
                    ("curve", "Yield Curve Positive"), ("nfci", "Chicago Fed NFCI Below 0")]
    rows = [(k, l) for k, l in rows if k in V and V[k].notna().any()]
    n = len(V)
    extra = extra or [("volscale", "Vol Scaler", lambda v: f"{v:.2f}"),
                      ("suite_v2", "Suite v2 Exposure (Live)", lambda v: f"{v:.0%}")]
    extra = [e for e in extra if e[0] == "volscale" or (e[0] in E and E[e[0]].notna().any())]
    fig, ax = plt.subplots(figsize=(10, 0.45 * (len(rows) + len(extra or [])) + 1.2))
    ax.grid(False)
    for i, (k, _) in enumerate(rows):
        for j, v in enumerate(V[k]):
            if pd.isna(v):
                ax.text(j + 0.5, i + 0.5, "n/a", ha="center", va="center", fontsize=7.5, color=INK2)
                continue
            ax.add_patch(mpatches.Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, color=ON if v == 1 else OFF,
                                            alpha=0.85 if v == 1 else 0.75, lw=0))
            ax.text(j + 0.5, i + 0.5, "On" if v == 1 else "Off", ha="center", va="center", fontsize=7.5, color="white")
    for r, (k, _, fmt) in enumerate(extra, start=len(rows)):
        src = V if k == "volscale" else E
        for j, v in enumerate(src[k]):
            ax.add_patch(mpatches.Rectangle((j + 0.04, r + 0.06), 0.92, 0.88, color="#efefef", lw=0))
            ax.text(j + 0.5, r + 0.5, fmt(v) if pd.notna(v) else "n/a", ha="center", va="center", fontsize=7.5, color=INK)
    labels = [l for _, l in rows] + [l for _, l, _ in extra]
    ax.set_xlim(0, n); ax.set_ylim(len(labels), 0)
    ax.set_yticks(np.arange(len(labels)) + 0.5, labels)
    ax.set_xticks(np.arange(n) + 0.5, [d.strftime("%b\n%y") if d.month in (1, 4, 7, 10) or j == n - 1 else ""
                                       for j, d in enumerate(V.index)], fontsize=8.5)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(f"Votes Over The Last {months} Months (Signal Month)")
    _save(fig, fname)


# ---------------------------------------------------------------- 7. vote track record
def forward_max_drawdown(px: pd.Series, horizon: int = 12) -> pd.Series:
    """Worst fall from month-end t to any month-end in t+1..t+horizon. NaN without a full window."""
    vals = px.values
    out = np.full(len(px), np.nan)
    for i in range(len(px) - horizon):
        w = vals[i + 1:i + 1 + horizon]
        if np.isfinite(vals[i]) and np.isfinite(w).all():
            out[i] = w.min() / vals[i] - 1
    return pd.Series(out, index=px.index)


def drawdown_episodes(px: pd.Series, depth: float = -0.20, window: int = 12, merge_gap: int = 3) -> pd.DataFrame:
    """Falls of at least `depth` below the trailing `window`-month high, on month-end closes.

    Measuring from a trailing high (not the all-time high) means a crash inside a long
    bear market (2008 after 2000) counts as its own episode. Runs of qualifying months
    separated by at most `merge_gap` months are one episode. Peak = the trailing high
    before the run; trough = the lowest close in the run.
    """
    px = px.dropna()
    hi = px.rolling(window, min_periods=1).max()
    flag = (px / hi - 1) <= depth
    idx = list(px.index)
    runs, cur, last = [], None, None
    for i, f in enumerate(flag):
        if f:
            if cur is not None and i - last <= merge_gap + 1:
                cur[1] = i
            else:
                if cur is not None:
                    runs.append(cur)
                cur = [i, i]
            last = i
    if cur is not None:
        runs.append(cur)
    rows = []
    for a, b in runs:
        pk = px.iloc[max(0, a - window + 1):a + 1].idxmax()
        tr = px.iloc[a:b + 1].idxmin()
        if rows and rows[-1]["peak"] == pk:  # same peak: one episode, keep the deeper trough
            if px[tr] < px[rows[-1]["trough"]]:
                rows[-1].update(trough=tr, depth=px[tr] / px[pk] - 1)
            continue
        rows.append(dict(peak=pk, trough=tr, depth=px[tr] / px[pk] - 1))
    return pd.DataFrame(rows, columns=["peak", "trough", "depth"])


def vote_track_record(panel: pd.DataFrame, votes: pd.DataFrame, exposures: pd.DataFrame):
    tests = {
        "Trend": votes["trend"], "FCI": votes["fci"], "Yield Curve": votes["curve"],
        "Low Vol (Scaler = 1)": (votes["volscale"] >= 1).astype(float).where(votes["volscale"].notna()),
    }
    if "suite_v2" in exposures and exposures["suite_v2"].notna().any():
        tests.update({
            "Real Rate": votes["real_rate"], "NFCI": votes["nfci"],
            "Suite v2 >= 50%": (exposures["suite_v2"] >= 0.5).astype(float).where(exposures["suite_v2"].notna()),
        })
    return track_record(panel["nasdaq100"], tests, start="1986-11")


def track_record(px: pd.Series, tests: dict, start: str):
    """Fall odds by vote state and episode coverage for any month-end price series."""
    fdd = forward_max_drawdown(px)
    fall = (fdd <= -0.20).where(fdd.notna())
    rows = []
    for name, v in tests.items():
        ok = v.notna() & fall.notna()
        rows.append(dict(vote=name, p_on=fall[ok & (v == 1)].mean(), p_off=fall[ok & (v == 0)].mean(),
                         n_on=int((ok & (v == 1)).sum()), n_off=int((ok & (v == 0)).sum())))
    stats = pd.DataFrame(rows).set_index("vote")
    base = fall.dropna().mean()

    eps = drawdown_episodes(px.loc[start:])
    cov = {}
    for _, e in eps.iterrows():
        win = slice(e.peak, min(e.trough, e.peak + pd.DateOffset(months=3)))
        cov[e.peak] = {name: bool((v.loc[win] < 0.5).any()) if v.loc[win].notna().any() else np.nan
                       for name, v in tests.items()}
    coverage = pd.DataFrame(cov).T
    coverage.index.name = "peak"
    if not eps.empty:
        coverage["depth"] = eps.set_index("peak")["depth"]
    return stats, base, coverage


def plot_vote_track_record(stats: pd.DataFrame, base: float, coverage: pd.DataFrame, label="Nasdaq 100",
                           since="1986", fname="vote_track_record.png"):
    fig = plt.figure(figsize=(10, 7.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 1.15], hspace=0.45)
    a1 = fig.add_subplot(gs[0])
    y = np.arange(len(stats))
    h = 0.36
    a1.barh(y - h / 2 - 0.02, stats["p_on"], h, color=ON, label="Vote On")
    a1.barh(y + h / 2 + 0.02, stats["p_off"], h, color=OFF, label="Vote Off")
    for i, (_, r) in enumerate(stats.iterrows()):
        a1.text(r.p_on + 0.006, i - h / 2 - 0.02, f"{r.p_on:.0%}", va="center", fontsize=9, color=INK)
        a1.text(r.p_off + 0.006, i + h / 2 + 0.02, f"{r.p_off:.0%}", va="center", fontsize=9, color=INK)
    a1.axvline(base, color=INK2, lw=1.2, ls="--")
    a1.annotate(f"All Months: {base:.0%}", (base, 1.0), xycoords=("data", "axes fraction"), xytext=(4, -2),
                textcoords="offset points", fontsize=9, color=INK2, va="top")
    a1.set_yticks(y, stats.index)
    a1.invert_yaxis()
    a1.xaxis.set_major_formatter(pct)
    a1.set_xlim(0, max(stats[["p_on", "p_off"]].max().max() * 1.25, base * 1.3))
    a1.grid(axis="y", visible=False)
    a1.legend(loc="lower right", fontsize=9.5)
    a1.set_title(f"Chance Of A 20%+ {label} Fall Within 12 Months, By Vote (Since {since})")

    a2 = fig.add_subplot(gs[1])
    a2.grid(False)
    cols = [c for c in coverage.columns if c != "depth"]
    for i, (pk, r) in enumerate(coverage.iterrows()):
        for j, c in enumerate(cols):
            v = r[c]
            colr = "#f7f7f7" if pd.isna(v) else ("#3d3d3d" if v else "#e4e4e4")
            a2.add_patch(mpatches.Rectangle((j + 0.04, i + 0.08), 0.92, 0.84, color=colr, lw=0))
            a2.text(j + 0.5, i + 0.5, "n/a" if pd.isna(v) else ("Warned" if v else "Missed"), ha="center",
                    va="center", fontsize=8.5, color="white" if v is True or v == 1 else INK)
    a2.set_xlim(0, len(cols)); a2.set_ylim(len(coverage), 0)
    a2.set_xticks(np.arange(len(cols)) + 0.5, cols, fontsize=9)
    a2.xaxis.tick_top()
    a2.set_yticks(np.arange(len(coverage)) + 0.5,
                  [f"{pk:%b %Y}  ({r.depth:.0%})" for pk, r in coverage.iterrows()], fontsize=9)
    a2.tick_params(length=0)
    for s in a2.spines.values():
        s.set_visible(False)
    a2.set_title("Did The Vote Turn Off At The Peak Or Within 3 Months? (20%+ Falls, Month-End Closes)",
                 fontsize=11.5, pad=28)
    fig.savefig(ASSET_DIR / fname, dpi=160, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- 8. shadow performance
def plot_shadow_performance(perf: pd.DataFrame, keys=("buy_hold", "trend_only", "suite_v2"),
                            fname="shadow_performance.png", names=None):
    """Cumulative return since the shadow log started. Needs at least 2 held months."""
    if perf is None or len(perf) < 2:
        return False
    idx = pd.PeriodIndex(perf["held_month"], freq="M").to_timestamp()
    fig, ax = plt.subplots(figsize=(10, 4))
    series = {}
    for k in keys:
        s = pd.Series((1 + perf[k].values).cumprod() - 1, index=idx)
        start = pd.Series([0.0], index=[idx[0] - pd.offsets.MonthBegin(1)])
        s = pd.concat([start, s])
        series[k] = s
        ax.plot(s.index, s, color=COLORS[k], lw=2, ls="--" if k in DASHED else "-", label=_nm(k, names),
                marker="o", ms=4)
    ax.yaxis.set_major_formatter(pct)
    ax.axhline(0, color=INK2, lw=0.8)
    ax.set_title("Shadow Record: Cumulative Return Since Tracking Began (Out Of Sample)")
    ax.legend(loc="upper left", fontsize=9.5)
    _end_labels(ax, series, fmt=lambda v: f"{v:+.1%}", names=names)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    fig.tight_layout(rect=(0, 0, 0.84, 1))
    fig.savefig(ASSET_DIR / fname, dpi=160)
    plt.close(fig)
    return True


OBSOLETE_ASSETS = ["ndx_forward_returns_by_fci_quartile.png"]
