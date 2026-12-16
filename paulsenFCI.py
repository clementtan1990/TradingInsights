"""Build the FCI dashboard: python paulsenFCI.py

Uses the FRED API when FRED_API_KEY is set, otherwise FRED's keyless CSV
download. Model logic lives in the `insights` package.
"""
from insights.backtest import build_strategy_panel, metrics_table
from insights.config import ASSET_DIR, DATA_DIR, MAPPING, OUTPUT_DIR, START_DATE
from insights.data import load_raw_data
from insights.report import (
    build_dashboard_html,
    forward_returns_by_quartile,
    latest_signal_row,
    plot_drawdown,
    plot_fci_vs_nasdaq,
    plot_strategy_equity,
)
from insights.signals import build_paulsen_fci


def main():
    for d in (OUTPUT_DIR, ASSET_DIR, DATA_DIR):
        d.mkdir(parents=True, exist_ok=True)

    raw, last_obs = load_raw_data(MAPPING, START_DATE)
    transformed, flags, count, indicator = build_paulsen_fci(raw)
    panel = build_strategy_panel(transformed, indicator)
    metrics = metrics_table(panel)

    raw.to_csv(DATA_DIR / "raw_fred_data.csv")
    last_obs.to_csv(DATA_DIR / "data_freshness.csv")
    transformed.to_csv(DATA_DIR / "transformed_data.csv")
    flags.to_csv(DATA_DIR / "paulsen_component_flags.csv")
    count.rename("monthly_count").to_csv(DATA_DIR / "paulsen_monthly_count.csv")
    indicator.rename("fci_3m_avg").to_csv(DATA_DIR / "paulsen_fci_indicator.csv")
    panel.to_csv(DATA_DIR / "strategy_panel.csv")
    metrics.to_csv(DATA_DIR / "backtest_metrics.csv")

    plot_fci_vs_nasdaq(panel)
    plot_strategy_equity(panel)
    plot_drawdown(panel)
    forward_returns_by_quartile(panel)
    build_dashboard_html(panel, metrics, last_obs, flags)

    latest = latest_signal_row(panel)
    print("\nDashboard generated successfully.")
    print(f"Signal month: {latest.name:%Y-%m}")
    print(f"FCI: {latest['fci']:.2f}  FCI OK: {bool(latest['fci_ok'])}  Trend OK: {bool(latest['trend_ok'])}")
    print(metrics.round(3).to_string())


if __name__ == "__main__":
    main()
