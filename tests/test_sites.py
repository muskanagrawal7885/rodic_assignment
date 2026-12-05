"""Site grouping on small, hand-placed layouts (coordinates in metres)."""
import numpy as np
import pandas as pd
import pytest

from src import sites
from src.config import load_config

CFG = load_config()
PROJ = sites.make_projection(CFG["state_bbox"]["CA"])
FLAGS = CFG["sites"]["intersection_flags"]


def crashes(rows, period="before"):
    """rows: (x_m, y_m, street, flagged[, severity])"""
    x = np.array([r[0] for r in rows], dtype=float)
    y = np.array([r[1] for r in rows], dtype=float)
    lat, lng = sites.to_latlng(x, y, PROJ)
    df = pd.DataFrame({
        "ID": [f"{period[0]}{i}" for i in range(len(rows))],
        "Start_Lat": lat,
        "Start_Lng": lng,
        "Street_norm": pd.Series([r[2] for r in rows], dtype="string"),
        "Severity": [r[4] if len(r) > 4 else 2 for r in rows],
        "Source": "Source1",
        "City": "TESTVILLE",
        "County": "TEST",
        "period": period,
    })
    for f in FLAGS + ["Crossing", "Railway"]:
        df[f] = False
    df["Junction"] = [r[3] for r in rows]
    return df


# A cross-roads of MAIN ST (east-west) and 1ST ST (north-south) at (0, 0),
# with I-5 passing over it on a bridge, plus some crashes further along.
LAYOUT = (
    [(dx, 0, "MAIN ST", True) for dx in (-30, -10, 10, 30)]
    + [(0, dy, "1ST ST", True) for dy in (-40, 40)]
    + [(60, 0, "MAIN ST", False)]           # within 76 m, no flag -> still the intersection
    + [(5, 5, "I-5 N", False)]              # on the bridge above -> must NOT join it
    + [(400, 0, "MAIN ST", False), (420, 0, "MAIN ST", False)]   # mid-block stretch
    + [(5, 900, "I-5 N", False), (5, 950, "I-5 S", False)]      # both carriageways
)


def build(df):
    model = sites.build_sites(df, CFG, PROJ)
    return model, sites.assign_sites(df, model, PROJ)


def test_road_keys():
    s = pd.Series(["I-5 N", "SAN DIEGO FWY S", "AVE N", "MAIN ST", None], dtype="string")
    key, fwy = sites.road_keys(s)
    assert key.tolist()[:4] == ["I-5", "SAN DIEGO FWY", "AVE N", "MAIN ST"]
    assert pd.isna(key.iloc[4])
    assert fwy.tolist() == [True, True, False, False, False]


def test_bridges_are_freeway_class_but_bridge_street_is_not():
    s = pd.Series(["SAN FRANCISCO-OAKLAND BAY BRG E", "DUMBARTON BRIDGE", "BRIDGE ST"], dtype="string")
    key, fwy = sites.road_keys(s)
    assert fwy.tolist() == [True, True, False]
    assert key.iloc[0] == "SAN FRANCISCO-OAKLAND BAY BRG"


def test_freeway_names_in_one_cell_are_one_site():
    # I-5 and GOLDEN STATE FWY are the same road; names must not split the site
    # placed mid-cell: points exactly on a cell edge can round either way
    df = crashes([(200, 200, "I-5 N", False), (220, 205, "GOLDEN STATE FWY S", False)])
    _, a = build(df)
    assert a["site_id"].nunique() == 1


def test_parallel_streets_stay_separate():
    df = crashes([(200, 200, "MAIN ST", False), (200, 280, "OAK ST", False)])
    _, a = build(df)
    assert a["site_id"].nunique() == 2


def test_street_and_freeway_segments_never_share_an_id():
    df = crashes([(200, 200, "CA-1", False), (210, 200, "PACIFIC AVE", False)])
    _, a = build(df)
    assert a["site_id"].str[:3].tolist() == ["FS:", "SS:"]


def test_intersection_and_grade_separation():
    df = crashes(LAYOUT)
    _, a = build(df)
    at_node = a["site_type"].eq("intersection")
    # 4 MAIN + 2 1ST flagged crashes + the unflagged one at 60 m
    assert at_node.sum() == 7
    assert a.loc[at_node, "site_id"].nunique() == 1
    bridge = a.iloc[7]
    assert bridge["site_type"] == "freeway_segment"


def test_stretches_and_directions_merge():
    df = crashes(LAYOUT)
    _, a = build(df)
    assert a.iloc[8]["site_id"] == a.iloc[9]["site_id"]      # 20 m apart on MAIN ST
    assert a.iloc[8]["site_type"] == "street_segment"
    assert a.iloc[10]["site_id"] == a.iloc[11]["site_id"]    # I-5 N and I-5 S -> one road
    assert a.iloc[10]["road"] == "I-5"


def test_leader_cluster_does_not_chain():
    # flagged crashes every 20 m along 1 km: DBSCAN(eps=76) would make one cluster
    x = np.arange(0, 1000, 20, dtype=float)
    centres = sites.leader_cluster(x, np.zeros_like(x), 76)
    assert len(centres) >= 6
    # the line is covered evenly: no stretch between centres is left uncovered
    gaps = np.diff(np.sort(centres[:, 0]))
    assert gaps.max() <= 2 * 76


def test_leader_cluster_is_order_independent():
    rng = np.random.default_rng(0)
    x, y = rng.uniform(0, 2000, 300), rng.uniform(0, 2000, 300)
    a = sites.leader_cluster(x, y, 76)
    perm = rng.permutation(300)
    b = sites.leader_cluster(x[perm], y[perm], 76)
    assert np.array_equal(a, b)


def test_after_crashes_match_frozen_sites():
    before = crashes(LAYOUT)
    model, a = build(before)
    after = crashes([
        (20, 5, "MAIN ST", False),          # at the intersection
        (410, 0, "MAIN ST", False),         # same stretch as before
        (5000, 5000, "OAK AVE", False),     # nowhere near a before crash
    ], period="after")
    m = sites.match_to_sites(after, model, PROJ, set(a["site_id"]))
    assert m.iloc[0]["site_id"] == a.iloc[0]["site_id"]
    assert m.iloc[1]["site_id"] == a.iloc[8]["site_id"]
    assert pd.isna(m.iloc[2]["site_id"])


def test_build_refuses_after_period_rows():
    df = pd.concat([crashes(LAYOUT), crashes([(0, 0, "MAIN ST", True)], period="after")])
    with pytest.raises(ValueError, match="before-period"):
        sites.build_sites(df, CFG, PROJ)


def test_ids_are_reproducible():
    df = crashes(LAYOUT)
    _, a1 = build(df)
    _, a2 = build(df.sample(frac=1, random_state=1).sort_index())
    assert a1["site_id"].tolist() == a2["site_id"].tolist()


def test_site_table_counts():
    rows = [r + (3,) if i < 2 else r for i, r in enumerate(LAYOUT)]  # two severity-3 crashes
    df = crashes(rows)
    _, a = build(df)
    t = sites.site_table(df, a, PROJ, CFG)
    assert t["n_before"].sum() == len(df)
    assert (t["n_minor"] + t["n_major"] == t["n_before"]).all()
    node = t[t["site_type"] == "intersection"].iloc[0]
    assert node["n_before"] == 7 and node["n_major"] == 2
    assert node["roads"] == "MAIN ST & 1ST ST"
    # node coordinates are the centre, which is close to (0, 0)
    cx, cy = sites.to_xy(pd.DataFrame({"Start_Lat": [node["lat"]], "Start_Lng": [node["lng"]]}), PROJ)
    assert np.hypot(cx[0], cy[0]) < 45
