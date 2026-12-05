import matplotlib.pyplot as plt

from src import eda
from src.loader import load_state
from src.preprocessing import clean, missing_summary
from tests.conftest import FEATURES


def test_tables_and_figures_are_written(cfg, tmp_path):
    raw = load_state(cfg, use_cache=False)
    df, _ = clean(raw, cfg)
    out = tmp_path / "figs"

    by_source = eda.counts_by_year_source(df)
    assert by_source.loc["Total", "Total"] == len(df)

    share = eda.severity_share_by_year(df)
    assert (share.sum(axis=1).round(6) == 1).all()

    major = eda.major_share_by_year_source(df)
    # 2017 has one crash (A-3, Source1, severity 3) -> share 1.0
    assert major.loc[2017, "Source1"] == 1.0
    assert major.loc[2016, "Source1"] == 0.0

    eda.plot_missing(missing_summary(raw), out)
    eda.plot_severity(df, out)
    eda.plot_monthly_by_source(df, out, cfg["periods"])
    eda.plot_severity_by_year(share, out)
    eda.plot_hour_day(df, out)
    eda.plot_road_features(df, FEATURES, out)
    eda.plot_spatial(df, out)
    plt.close("all")

    assert len(list(out.glob("*.png"))) == 7
