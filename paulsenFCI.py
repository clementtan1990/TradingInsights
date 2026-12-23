"""Build the FCI dashboard: python paulsenFCI.py

Uses the FRED API when FRED_API_KEY is set, otherwise FRED's keyless CSV
download. Model logic lives in the `insights` package.
"""
import pandas as pd

from insights.backtest import build_strategy_panel, metrics_table
from insights.config import (ASSET_DIR, COST_PER_TURNOVER, DATA_DIR, MAPPING, OUTPUT_DIR,
                             PUBLICATION_DELAY_DAYS, START_DATE)
from insights.data import apply_publication_delay, build_monthly_panel, load_raw_series, realised_vol_monthly
from insights import charts
from insights.report import build_dashboard_html, latest_signal_row
from insights.signals import build_paulsen_fci
from insights.votes import (append_shadow_log_v2, compute_votes, shadow_performance,
                            suite_backtest, suite_exposures)


def main():
    for d in (OUTPUT_DIR, ASSET_DIR, DATA_DIR):
        d.mkdir(parents=True, exist_ok=True)

    today = pd.Timestamp.today().normalize()
    series = load_raw_series(MAPPING, START_DATE)
    raw, last_obs = build_monthly_panel(apply_publication_delay(series, PUBLICATION_DELAY_DAYS), today)
    transformed, flags, count, indicator = build_paulsen_fci(raw)
    panel = build_strategy_panel(transformed, indicator)
    metrics = metrics_table(panel)

    # Votes and the live rule (suite v2), with its append-only forward record.
    # The suite v1 log (docs/data/shadow_log.csv) was frozen on 2026-12-24 and is no longer appended.
    ndx_rvol = realised_vol_monthly(series["nasdaq100"], today)
    votes = compute_votes(transformed, indicator, ndx_rvol)
    exposures = suite_exposures(votes)
    shadow_log_v2 = append_shadow_log_v2(DATA_DIR / "shadow_log_v2.csv", votes, exposures, panel["nasdaq100"], today)
    # live rule and trend only follow from the logged trend and FCI votes
    log_rules = shadow_log_v2.assign(live=shadow_log_v2["trend"] * shadow_log_v2["fci"], trend_only=shadow_log_v2["trend"]) \
        if not shadow_log_v2.empty else shadow_log_v2
    shadow_perf_v2 = shadow_performance(log_rules, panel["ndx_ret"], panel["cash_ret"], keys=("suite_v2", "live", "trend_only"))
    suite_metrics = suite_backtest(exposures, panel["ndx_ret"], panel["cash_ret"], panel["in_sample"], COST_PER_TURNOVER)
    idx = panel.index
    suite_periods = {"1987-2026": suite_metrics,
                     "1987-2004": suite_backtest(exposures, panel["ndx_ret"], panel["cash_ret"],
                                                 panel["in_sample"] & (idx < "2005-01-01"), COST_PER_TURNOVER),
                     "2005-2026": suite_backtest(exposures, panel["ndx_ret"], panel["cash_ret"],
                                                 panel["in_sample"] & (idx >= "2005-01-01"), COST_PER_TURNOVER)}
    votes.join(exposures).to_csv(DATA_DIR / "votes_and_exposures.csv")
    pd.concat(suite_periods, names=["period", "rule"]).to_csv(DATA_DIR / "suite_backtest_metrics.csv")

    raw.to_csv(DATA_DIR / "raw_fred_data.csv")
    last_obs.to_csv(DATA_DIR / "data_freshness.csv")
    transformed.to_csv(DATA_DIR / "transformed_data.csv")
    flags.to_csv(DATA_DIR / "paulsen_component_flags.csv")
    count.rename("monthly_count").to_csv(DATA_DIR / "paulsen_monthly_count.csv")
    indicator.rename("fci_3m_avg").to_csv(DATA_DIR / "paulsen_fci_indicator.csv")
    panel.to_csv(DATA_DIR / "strategy_panel.csv")
    metrics.to_csv(DATA_DIR / "backtest_metrics.csv")

    # Charts
    R = charts.strategy_returns(panel, exposures)
    charts.plot_recent(panel, exposures["suite_v2"])
    charts.plot_fci_vs_nasdaq(panel, exposures["suite_v2"])
    charts.plot_fci_history(indicator, raw["recessions"])
    charts.plot_equity(R)
    charts.plot_drawdown(R)
    charts.plot_exposure_history(exposures)
    charts.plot_vote_heatmap(votes, exposures)
    track, base_rate, coverage = charts.vote_track_record(panel, votes, exposures)
    charts.plot_vote_track_record(track, base_rate, coverage)
    track.assign(base_rate=base_rate).to_csv(DATA_DIR / "vote_track_record.csv")
    coverage.to_csv(DATA_DIR / "vote_episode_coverage.csv")
    perf_chart = charts.plot_shadow_performance(shadow_perf_v2)
    for name in charts.OBSOLETE_ASSETS:  # charts the dashboard no longer shows
        (ASSET_DIR / name).unlink(missing_ok=True)
    (DATA_DIR / "forward_returns_by_fci_quartile.csv").unlink(missing_ok=True)

    build_dashboard_html(panel, metrics, last_obs, flags,
                         suite=dict(votes=votes, exposures=exposures, metrics=suite_metrics, periods=suite_periods,
                                    perf_chart=perf_chart,
                                    log_v2=shadow_log_v2, perf_v2=shadow_perf_v2))


    latest = latest_signal_row(panel)
    print("\nDashboard generated successfully.")
    print(f"Signal month: {latest.name:%Y-%m}")
    print(f"FCI: {latest['fci']:.2f}  FCI OK: {bool(latest['fci_ok'])}  Trend OK: {bool(latest['trend_ok'])}")
    print(metrics.round(3).to_string())
    last = exposures.dropna().iloc[-1]
    print(f"Suite exposures ({exposures.dropna().index[-1]:%Y-%m}): " + ", ".join(f"{k} {v:.0%}" for k, v in last.items()))
    print(f"Suite v2 shadow log: {len(shadow_log_v2)} month(s)")


if __name__ == "__main__":
    main()
