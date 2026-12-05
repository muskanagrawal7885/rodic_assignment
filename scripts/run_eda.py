"""Phase 2: load the state, clean it, and write EDA figures and tables.

Outputs
  data/processed/<STATE>_clean.parquet   cleaned crashes, used by later phases
  outputs/figures/0*_*.png               EDA figures
  outputs/eda/*.csv                      tables behind the figures
  outputs/eda/summary.md                 numbers only; interpretation goes in the notebook/README
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from src import eda  # noqa: E402
from src.config import load_config  # noqa: E402
from src.loader import load_state  # noqa: E402
from src.log import setup_logging  # noqa: E402
from src.preprocessing import clean, missing_summary  # noqa: E402


def main():
    setup_logging()
    cfg = load_config()
    state = cfg["state"]
    fig_dir = cfg["paths"]["figures"]
    table_dir = cfg["paths"]["outputs"] / "eda"
    table_dir.mkdir(parents=True, exist_ok=True)

    raw = load_state(cfg)
    missing = missing_summary(raw)

    df, funnel = clean(raw, cfg)
    del raw
    df.to_parquet(cfg["paths"]["processed"] / f"{state}_clean.parquet", index=False)

    features = [c for c in cfg["road_features"] if c in df]
    by_source = eda.counts_by_year_source(df)
    sev_share = eda.severity_share_by_year(df)
    feat_share = eda.feature_share_by_year(df, features)
    major_share = eda.major_share_by_year_source(df)

    missing.to_csv(table_dir / "missing_share.csv")
    by_source.to_csv(table_dir / "counts_by_year_source.csv")
    sev_share.to_csv(table_dir / "severity_share_by_year.csv")
    feat_share.to_csv(table_dir / "feature_share_by_year.csv")
    major_share.to_csv(table_dir / "major_share_by_year_source.csv")

    eda.plot_missing(missing, fig_dir)
    eda.plot_severity(df, fig_dir)
    eda.plot_monthly_by_source(df, fig_dir, cfg["periods"])
    eda.plot_severity_by_year(sev_share, fig_dir)
    eda.plot_hour_day(df, fig_dir)
    eda.plot_weather(df, fig_dir)
    eda.plot_road_features(df, features, fig_dir)
    eda.plot_spatial(df, fig_dir)
    plt.close("all")

    lines = [f"# EDA summary - {state}", ""]
    if cfg["loading"].get("sample_frac"):
        lines += [f"**SAMPLE MODE ({cfg['loading']['sample_frac']:.0%} of rows) - not final numbers**", ""]
    lines += ["## Cleaning funnel", "", "| step | rows left | removed |", "|---|---:|---:|"]
    lines += [f"| {name} | {left:,} | {removed:,} |" for name, left, removed in funnel]
    lines += ["", "## Crashes by period", ""]
    for period, rows in df.groupby("period")["Start_Time"]:
        years = (rows.max() - rows.min()).days / 365.25
        lines.append(f"- {period}: {len(rows):,} crashes, {rows.min():%Y-%m-%d} to {rows.max():%Y-%m-%d} "
                     f"({years:.2f} years, {len(rows) / years:,.0f} per year)")
    lines.append(f"- outside both periods: {df['period'].isna().sum():,}")
    lines += ["", "## Crashes by year and source", "", by_source.to_markdown()]
    lines += ["", "## Severity share by year", "", sev_share.to_markdown()]
    lines += ["", "## Share of Severity 3-4 by year and source", "", major_share.to_markdown()]
    lines += ["", "## Road-feature share by year", "", feat_share.to_markdown()]
    (table_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))


if __name__ == "__main__":
    main()
