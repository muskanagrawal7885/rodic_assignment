"""Phase 6 evaluation helpers on tiny hand-made crash tables."""
import numpy as np
import pandas as pd
import pytest

from src import evaluation as E


def crashes(rows):
    """rows: (site_id, source, severity, timestamp)"""
    return pd.DataFrame(rows, columns=["site_id", "Source", "Severity", "Start_Time"]).assign(
        Start_Time=lambda d: pd.to_datetime(d["Start_Time"]))


AFTER = crashes([
    ("A", "Source1", 2, "2020-01-03"), ("A", "Source2", 3, "2020-01-04"),
    ("A", "Source2", 4, "2020-02-10"), ("B", "Source1", 2, "2020-03-01"),
    (None, "Source1", 2, "2020-03-02"),     # unmatched: never counted
])


def test_after_counts():
    c = E.after_counts(AFTER, pd.Index(["A", "B", "C"]), [3, 4], weight=3)
    assert c.loc["A"].tolist() == [3, 2, 2, 2, 1 + 3 * 2]   # total, major, source2, source2_major, weighted
    assert c.loc["B", "total"] == 1 and c.loc["C", "total"] == 0


def test_site_consistency_and_rank_difference():
    values = pd.Series({"A": 10, "B": 3, "C": 7})
    assert E.site_consistency(["A", "C"], values) == 17
    before = pd.Series({"A": 1, "B": 2, "C": 3})
    after = pd.Series({"A": 3, "B": 1, "C": 2})
    assert E.total_rank_difference(["A", "B"], before, after) == 2 + 1


def test_source_trend_follows_each_source():
    before = crashes([("A", "Source1", 2, "2018-01-01")] * 2 + [("A", "Source2", 2, "2018-01-01")] * 2
                     + [("B", "Source2", 2, "2018-01-01")] * 4)
    after = crashes([("A", "Source1", 2, "2020-01-01")] * 6 + [("B", "Source2", 2, "2020-01-01")] * 3)
    # Source1: 2 -> 6 (x3); Source2: 6 -> 3 (x0.5); one year each
    trend, growth = E.source_trend(before, after, pd.Index(["A", "B"]), 1.0, 1.0)
    assert growth["Source1"] == pytest.approx(3.0)
    assert growth["Source2"] == pytest.approx(0.5)
    assert trend["A"] == pytest.approx(2 * 3 + 2 * 0.5)
    assert trend["B"] == pytest.approx(4 * 0.5)


def test_continuity_flag_only_judges_busy_sites():
    rows = []
    # A: 20 a year in 2016-2018, 1 in 2019 -> flagged
    for y in (2016, 2017, 2018):
        rows += [("A", "Source2", 2, f"{y}-06-01")] * 20
    rows += [("A", "Source2", 2, "2019-06-01")]
    # B: 2 a year then 0 in 2019 -> quiet but small, not judged
    for y in (2016, 2017, 2018):
        rows += [("B", "Source2", 2, f"{y}-06-01")] * 2
    flags = E.continuity_flag(crashes(rows), pd.Index(["A", "B"]), pd.Timestamp("2019-01-01"),
                              pd.Timestamp("2016-01-01"), threshold=0.25, min_rate=12)
    assert flags.tolist() == [True, False]


def test_area_counts_ignore_road_names():
    # a node at (0, 0) with radius 76 m and a street stretch in cell (2, 0) of 500 m
    xy = pd.DataFrame({
        "x": [10, -50, 200, 1100, 1400, 1600],
        "y": [0, 20, 0, 100, 400, 100],
        "Severity": [3, 2, 2, 4, 2, 2],
    })
    out = E.area_counts(xy, ["INT:0:0", "SS:MAIN ST:2:0", "FS:9:9"], {"intersection": 76, "interchange": 150},
                        500, [3, 4])
    assert out.loc["INT:0:0"].tolist() == [2, 1]          # the crash at 200 m is outside
    assert out.loc["SS:MAIN ST:2:0"].tolist() == [2, 1]   # x 1100 and 1400 in cell 2; 1600 is in cell 3
    assert out.loc["FS:9:9"].tolist() == [0, 0]


def test_major_by_source():
    g = E.major_by_source(AFTER, ["A", "B"], [3, 4])
    assert g.loc["Source2", "crashes"] == 2 and g.loc["Source2", "major"] == 2
    assert g.loc["Source1", "major_share"] == 0


def test_week_block_bootstrap_keeps_totals_on_average():
    rng = np.random.default_rng(0)
    days = pd.date_range("2020-01-01", "2021-12-31", freq="D")
    rows = [("A" if rng.random() < 0.6 else "B", "Source1", 3 if rng.random() < 0.2 else 2, d)
            for d in days for _ in range(rng.poisson(2))]
    after = crashes(rows)
    boot = E.week_block_bootstrap(after, {"x": ["A"], "y": ["A", "B"]}, [3, 4], 3, reps=400, seed=1)
    assert boot["x_total"].mean() == pytest.approx((after["site_id"] == "A").sum(), rel=0.03)
    assert (boot["y_total"] >= boot["x_total"]).all()
    lo, hi = E.percentile_ci(boot["x_total"])
    assert lo < (after["site_id"] == "A").sum() < hi
