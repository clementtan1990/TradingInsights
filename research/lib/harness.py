"""Standard evaluation harness for candidate indicator votes.

Every candidate goes through the same battery so results are comparable and hard
to cherry-pick. See research/PROTOCOL.md for the pass criteria.

A *vote* is a monthly Series in [0, 1] (1 = risk-on, 0 = risk-off, NaN while not
yet available), dated at month-end t, using only data public by the end of t
(apply release lags inside the vote function). Positions are held in t+1.

Usage (from a scratch working directory, with the repo on sys.path):

    from research.lib.harness import Lab
    lab = Lab()                       # downloads and caches FRED data
    res = lab.evaluate("unemployment trend", lambda L, w: L.vote_below_ma(L.m("UNRATE", lag=1), w),
                       grid=[6, 12, 18], default=12)
    print(res.summary())
"""
from __future__ import annotations

import io
import os
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

FREDGRAPH = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}"
COST = 0.001  # per unit of turnover
PERIODS = {  # name: (equity, start, end)
    "COMP 1972-86 (unseen)": ("COMP", "1972-01", "1986-12"),
    "NDX 1987-2004": ("NDX", "1987-01", "2004-12"),
    "NDX 2005-26": ("NDX", "2005-01", "2026-12"),
}


# ---------------------------------------------------------------- data
class Data:
    def __init__(self, cache: str | Path | None = None, end: str | None = None):
        self.cache = Path(cache or os.environ.get("TI_CACHE", Path.home() / ".cache" / "tradinginsights"))
        self.cache.mkdir(parents=True, exist_ok=True)
        # last complete month: drop the current (partial) month
        self.end = pd.Timestamp(end) if end else pd.Timestamp.today().to_period("M").to_timestamp()
        self._mem: dict[str, pd.Series] = {}

    def daily(self, code: str) -> pd.Series:
        if code not in self._mem:
            f = self.cache / f"{code}.csv"
            if not f.exists():
                with urllib.request.urlopen(FREDGRAPH.format(code=code), timeout=60) as r:
                    f.write_bytes(r.read())
            s = pd.read_csv(f, index_col=0, parse_dates=True, na_values=".").iloc[:, 0]
            self._mem[code] = pd.to_numeric(s, errors="coerce").dropna()
        return self._mem[code]

    def m(self, code: str, how: str = "last", lag: int = 0) -> pd.Series:
        """Monthly series labelled by month start, complete months only, shifted by `lag` months."""
        s = self.daily(code)
        s = s[s.index < self.end]
        g = s.groupby(s.index.to_period("M"))
        out = g.last() if how == "last" else g.mean()
        out.index = out.index.to_timestamp()
        return out.shift(lag) if lag else out


# ---------------------------------------------------------------- results
@dataclass
class Result:
    name: str
    default: object
    auc: dict = field(default_factory=dict)
    coverage: pd.DataFrame | None = None
    periods: pd.DataFrame | None = None
    composite: pd.DataFrame | None = None
    neighbourhood: pd.DataFrame | None = None
    bootstrap: dict = field(default_factory=dict)
    time_off: float = np.nan
    corr: dict = field(default_factory=dict)
    checks: dict = field(default_factory=dict)

    def summary(self) -> str:
        lines = [f"=== {self.name} (default {self.default}) ===",
                 f"AUC 12m DD>=20%: {self.auc}", f"time off: {self.time_off:.0%}  corr with votes: {self.corr}",
                 "coverage:", self.coverage.to_string(), "standalone & with trend by period:", self.periods.round(3).to_string(),
                 "composite (NDX 1987+):", self.composite.round(3).to_string(),
                 "neighbourhood dSharpe vs trend (mean with trend):", self.neighbourhood.round(3).to_string(),
                 f"bootstrap: {self.bootstrap}", f"checks: {self.checks}"]
        return "\n".join(lines)

    def row(self) -> dict:
        p = self.periods
        g = lambda per, col: p.loc[(per, "mean(trend,cand)"), col] - p.loc[(per, "trend"), col]
        return {
            "candidate": self.name,
            "default": self.default,
            "AUC NDX": self.auc.get("NDX"), "AUC COMP": self.auc.get("COMP"),
            "episodes warned": self.coverage["warned"].mean() if self.coverage is not None else np.nan,
            "time off": self.time_off,
            **{f"dSharpe {k.split(' ')[0]} {k.split(' ')[1]}": g(k, "sharpe") for k in PERIODS},
            "dMaxDD NDX 87-26": self.composite.loc["mean(FCI,trend,cand)", "maxdd"] - self.composite.loc["mean(FCI,trend)", "maxdd"],
            "dSharpe vs 2-vote": self.composite.loc["mean(FCI,trend,cand)", "sharpe"] - self.composite.loc["mean(FCI,trend)", "sharpe"],
            "plateau": self.neighbourhood["dSharpe_all"].gt(0).mean(),
            "P(better) boot": self.bootstrap.get("p_better"),
            "passes": sum(self.checks.values()), "of": len(self.checks),
        }


# ---------------------------------------------------------------- lab
class Lab:
    def __init__(self, data: Data | None = None, fci: pd.Series | None = None):
        self.d = data or Data()
        self.px = {"NDX": self.d.m("NASDAQ100"), "COMP": self.d.m("NASDAQCOM")}
        self.ret = {k: v.pct_change(fill_method=None) for k, v in self.px.items()}
        self.cash = self.d.m("TB3MS") / 1200
        self.trend = {k: self._trend(v, 10) for k, v in self.px.items()}
        self.fci_vote = None if fci is None else (fci < 6).astype(float).where(fci.notna())
        self.episodes = {k: self._episodes(self.d.daily({"NDX": "NASDAQ100", "COMP": "NASDAQCOM"}[k])) for k in self.px}
        self.fwd_dd = {k: self._fwd_maxdd(k, 12) for k in self.px}

    # ---- vote helpers (all return 1 = risk-on)
    @staticmethod
    def _trend(px, n):
        ma = px.rolling(n).mean()
        return (px > ma).astype(float).where(ma.notna())

    @staticmethod
    def vote_below_ma(x: pd.Series, n: int) -> pd.Series:
        """1 when x is at or below its n-month average (e.g. unemployment, spreads)."""
        ma = x.rolling(n).mean()
        return (x <= ma).astype(float).where(ma.notna() & x.notna())

    @staticmethod
    def vote_above_ma(x: pd.Series, n: int) -> pd.Series:
        ma = x.rolling(n).mean()
        return (x > ma).astype(float).where(ma.notna() & x.notna())

    @staticmethod
    def vote_threshold(x: pd.Series, th: float, on_below: bool = True) -> pd.Series:
        v = (x < th) if on_below else (x > th)
        return v.astype(float).where(x.notna())

    # ---- internals
    def _episodes(self, d: pd.Series, depth=-0.2):
        d = d[d.index < self.d.end]
        hi = d.rolling(252, min_periods=1).max()
        inep = (d / hi - 1) <= depth
        eps, start, last = [], None, None
        pos = {t: i for i, t in enumerate(d.index)}
        for t, v in inep.items():
            if v:
                if start is None or pos[t] - pos[last] > 60:
                    if start is not None:
                        eps.append((start, last))
                    start = t
                last = t
        if start is not None:
            eps.append((start, last))
        out = []
        for s, e in eps:
            pk = d.loc[:s].iloc[-252:].idxmax()
            tr = d.loc[pk:e].idxmin()
            out.append((pk, tr, d[tr] / d[pk] - 1))
        return pd.DataFrame(out, columns=["peak", "trough", "depth"]).drop_duplicates("peak", keep="last")

    def _fwd_maxdd(self, eq, h):
        d = self.d.daily({"NDX": "NASDAQ100", "COMP": "NASDAQCOM"}[eq])
        d = d[d.index < self.d.end]
        per = d.index.to_period("M")
        m_last = d.groupby(per).last()
        out = {}
        months = list(m_last.index)
        for i, p in enumerate(months):
            if i + h >= len(months):
                out[p.to_timestamp()] = np.nan
                continue
            seg = d[(per > p) & (per <= months[i + h])].values
            path = np.r_[m_last.iloc[i], seg]
            out[p.to_timestamp()] = (path / np.maximum.accumulate(path) - 1).min()
        return pd.Series(out)

    def backtest(self, sig, eq):
        r = self.ret[eq]
        pos = sig.reindex(r.index).shift(1)
        to = pos.diff().abs().fillna(0)
        c = self.cash.reindex(r.index)
        return (pos * r + (1 - pos) * c - COST * to).where(pos.notna()), pos

    def stats(self, ret, pos, mask):
        ret, pos, c = ret[mask], pos[mask], self.cash.reindex(ret.index)[mask]
        if len(ret) < 24:
            return {}
        eq = (1 + ret).cumprod()
        vol = ret.std() * 12 ** 0.5
        return dict(cagr=eq.iloc[-1] ** (12 / len(ret)) - 1, vol=vol, sharpe=(ret - c).mean() * 12 / vol,
                    maxdd=(eq / eq.cummax() - 1).min(), exposure=pos.mean(), switches=int((pos.diff().abs() > 0).sum()),
                    months=len(ret))

    def _mask(self, eq, a, b, *sigs):
        r = self.ret[eq]
        m = pd.Series(False, index=r.index)
        m.loc[a:b] = True
        m &= r.notna() & self.cash.reindex(r.index).notna()
        for s in sigs:
            m &= s.reindex(r.index).shift(1).notna()
        return m

    @staticmethod
    def auc(score, y):
        m = score.notna() & y.notna()
        s, y = score[m], y[m].astype(bool)
        n1, n0 = y.sum(), (~y).sum()
        if not n1 or not n0:
            return np.nan
        r = s.rank()
        return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))

    def _sharpe_diff_boot(self, a, b, mask, n=3000, L=24, seed=0):
        A, B, C = a[mask].values, b[mask].values, self.cash.reindex(a.index)[mask].values
        rng = np.random.default_rng(seed)
        sh = lambda x, c: (x - c).mean() / x.std() * 12 ** 0.5
        k = len(A)
        ds = []
        for _ in range(n):
            st = rng.integers(0, k - L, size=k // L + 1)
            idx = np.concatenate([np.arange(s, s + L) for s in st])[:k]
            ds.append(sh(A[idx], C[idx]) - sh(B[idx], C[idx]))
        ds = np.array(ds)
        return dict(point=round(sh(A, C) - sh(B, C), 3), ci90=(round(np.percentile(ds, 5), 3), round(np.percentile(ds, 95), 3)),
                    p_better=round(float((ds > 0).mean()), 2))

    # ---- the battery
    def evaluate(self, name, vote_fn, grid, default, continuous=False):
        """vote_fn(lab, param) -> monthly vote Series in [0,1]."""
        V = vote_fn(self, default)
        g = lambda x, eq: x[eq] if isinstance(x, dict) else x  # price-based votes are per equity
        v = g(V, "COMP")
        res = Result(name=name, default=default)

        # 1. prediction
        for eq in ("NDX", "COMP"):
            y = (self.fwd_dd[eq] <= -0.2).where(self.fwd_dd[eq].notna())
            yy = y.loc["1972":] if eq == "COMP" else y.loc["1987":]
            res.auc[eq] = round(self.auc(1 - g(V, eq).reindex(yy.index), yy), 2)
        res.time_off = float(1 - v.loc["1972":].mean())
        votes = {"trend": self.trend["COMP"]}
        if self.fci_vote is not None:
            votes["fci"] = self.fci_vote
        res.corr = {k: round(float(v.corr(x)), 2) for k, x in votes.items()}

        # 2. episode coverage (COMP since 1972): off at the peak month or within 3 months after it, before the trough
        rows = []
        for _, e in self.episodes["COMP"].iterrows():
            pk, tr = e.peak.to_period("M").to_timestamp(), e.trough.to_period("M").to_timestamp()
            if pk < pd.Timestamp("1972-06-01"):
                continue
            w = v.loc[pk: min(tr, pk + pd.DateOffset(months=3))]
            rows.append(dict(peak=e.peak.date(), depth=round(e.depth, 2), warned=bool((w < 0.5).any()) if w.notna().any() else np.nan))
        res.coverage = pd.DataFrame(rows).set_index("peak")

        # 3. standalone & with trend, by period
        prow = {}
        for per, (eq, a, b) in PERIODS.items():
            T, ve = self.trend[eq], g(V, eq)
            m = self._mask(eq, a, b, ve, T)
            for lab, sig in [("buy&hold", pd.Series(1.0, index=self.ret[eq].index)), ("trend", T), ("cand", ve),
                             ("mean(trend,cand)", (T + ve) / 2), ("trend AND cand", T * ve)]:
                prow[(per, lab)] = self.stats(*self.backtest(sig, eq), m)
        res.periods = pd.DataFrame(prow).T

        # 4. composite with the FCI (NDX 1987+)
        T, v = self.trend["NDX"], g(V, "NDX")
        crow = {}
        if self.fci_vote is not None:
            F = self.fci_vote
            m = self._mask("NDX", "1987-01", "2026-12", v, T, F)
            for lab, sig in [("trend", T), ("live: FCI AND trend", F * T), ("mean(FCI,trend)", (F + T) / 2),
                             ("mean(FCI,trend,cand)", (F + T + v) / 3)]:
                crow[lab] = self.stats(*self.backtest(sig, "NDX"), m)
            res.composite = pd.DataFrame(crow).T
            r3, _ = self.backtest((F + T + v) / 3, "NDX")
            r2, _ = self.backtest((F + T) / 2, "NDX")
            res.bootstrap["vs 2-vote (NDX)"] = self._sharpe_diff_boot(r3, r2, m)

        # 5. neighbourhood: mean(trend, cand) vs trend, all three periods pooled
        nrows = []
        for p in grid:
            VP = vote_fn(self, p)
            ds = []
            for per, (eq, a, b) in PERIODS.items():
                Tq, vp = self.trend[eq], g(VP, eq)
                m = self._mask(eq, a, b, vp, Tq)
                s1 = self.stats(*self.backtest((Tq + vp) / 2, eq), m).get("sharpe", np.nan)
                s0 = self.stats(*self.backtest(Tq, eq), m).get("sharpe", np.nan)
                ds.append(s1 - s0)
            nrows.append(dict(param=p, **{f"d_{k.split(' ')[0]}_{k.split(' ')[1]}": x for k, x in zip(PERIODS, ds)}, dSharpe_all=np.nanmean(ds)))
        res.neighbourhood = pd.DataFrame(nrows).set_index("param")

        # 6. bootstrap on COMP 1972-2026, mean(trend,cand) vs trend
        Tc, v = self.trend["COMP"], g(V, "COMP")
        m = self._mask("COMP", "1972-01", "2026-12", v, Tc)
        rc, _ = self.backtest((Tc + v) / 2, "COMP")
        rt, _ = self.backtest(Tc, "COMP")
        res.bootstrap["vs trend (COMP 72-26)"] = self._sharpe_diff_boot(rc, rt, m)
        res.bootstrap["p_better"] = res.bootstrap["vs trend (COMP 72-26)"]["p_better"]

        # 7. pass/fail checks (see PROTOCOL.md)
        p = res.periods
        d = lambda per: p.loc[(per, "mean(trend,cand)"), "sharpe"] - p.loc[(per, "trend"), "sharpe"]
        res.checks = {
            "predictive (AUC>=0.55 on both)": bool(min(res.auc.values()) >= 0.55),
            "helps unseen 1972-86": bool(d("COMP 1972-86 (unseen)") > 0),
            "helps both NDX sub-periods": bool(d("NDX 1987-2004") > 0 and d("NDX 2005-26") > 0),
            "plateau (>=2/3 of grid improves)": bool(res.neighbourhood["dSharpe_all"].gt(0).mean() >= 2 / 3),
            "bootstrap P(better)>=0.8": bool(res.bootstrap["p_better"] >= 0.8),
            "adds to FCI+trend composite": bool(res.composite is not None and
                                                res.composite.loc["mean(FCI,trend,cand)", "sharpe"] > res.composite.loc["mean(FCI,trend)", "sharpe"]),
        }
        return res
