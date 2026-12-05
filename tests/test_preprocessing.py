import pandas as pd

from src.loader import load_state
from src.preprocessing import assign_period, clean, invalid_coords, normalise_street

CA_BOX = {"lat": [32.4, 42.1], "lng": [-124.5, -114.1]}


def _clean(cfg):
    return clean(load_state(cfg, use_cache=False), cfg)


def test_funnel_counts(cfg):
    df, funnel = _clean(cfg)
    removed = {name: n for name, _, n in funnel}
    assert removed["unparseable Start_Time"] == 1   # A-10
    assert removed["invalid coordinates"] == 2      # A-8 missing, A-9 in New York
    assert removed["duplicate ID"] == 1             # second A-3
    assert removed["same minute + same point"] == 1 # A-2 duplicates A-1
    assert funnel[-1][1] == len(df) == 6
    assert sorted(df["ID"]) == ["A-1", "A-3", "A-4", "A-5", "A-6", "A-7"]


def test_near_duplicate_step_can_be_turned_off(cfg):
    cfg["cleaning"]["drop_near_duplicates"] = False
    df, _ = _clean(cfg)
    assert "A-2" in set(df["ID"])


def test_invalid_coords():
    df = pd.DataFrame({
        "Start_Lat": [34.0, None, 95.0, 40.7, 34.0],
        "Start_Lng": [-118.0, -118.0, -118.0, -74.0, -200.0],
    })
    assert invalid_coords(df).tolist() == [False, True, True, False, True]
    assert invalid_coords(df, CA_BOX).tolist() == [False, True, True, True, True]


def test_periods():
    years = pd.Series([2015, 2016, 2019, 2020, 2021, 2022])
    got = assign_period(years, {"before": [2016, 2019], "after": [2020, 2021]})
    assert got.tolist() == [pd.NA, "before", "before", "after", "after", pd.NA]


def test_period_column_in_clean(cfg):
    df, _ = _clean(cfg)
    by_id = df.set_index("ID")["period"]
    assert by_id["A-4"] == "before"   # 2019-12-31 23:59 stays in before
    assert by_id["A-5"] == "after"
    assert pd.isna(by_id["A-7"])      # 2022 is in neither period


def test_normalise_street():
    s = pd.Series(["Main Street", "main st", "  MARKET   street ", "Streetsboro Road", None])
    got = normalise_street(s).astype(object).tolist()
    assert got[:4] == ["MAIN ST", "MAIN ST", "MARKET ST", "STREETSBORO RD"]
    assert pd.isna(got[4])
