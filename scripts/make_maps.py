"""Phase 7: the top-50 map.

Main layer: EB top 50 (Phase 5). Second layer, off by default: raw-count
top 50. Sites that fail the 2019 continuity check (Phase 6; it uses
2016-2019 data only) keep their rank and get a red "data warning" ring.
Popups show 2020-2021 crashes, labelled as evaluation only.

Outputs
  outputs/maps/top50_map.html              interactive map
  outputs/figures/15_top50_map.png         static version for the slides
  outputs/rankings/top50_final.csv         the EB top 50 with the data-warning flag

Usage:  python scripts/make_maps.py
"""
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import pandas as pd  # noqa: E402

from src import evaluation as E  # noqa: E402
from src import maps  # noqa: E402
from src import ranking as R  # noqa: E402
from src.config import load_config  # noqa: E402
from src.log import setup_logging  # noqa: E402
from src.sites import make_projection  # noqa: E402

log = logging.getLogger("make_maps")
LA_ZOOM = {"lat": [33.70, 34.30], "lng": [-118.55, -117.70]}
FINAL_COLS = ["rank_eb", "rank_raw", "flagged", "site_type", "roads", "city", "county", "lat", "lng",
              "n_before", "n_major", "mu_before", "w", "eb_total", "p_major_post", "score",
              "eb_total_per_year", "mu_before_per_year", "after_total"]


def main():
    setup_logging()
    cfg = load_config()
    R.refuse_sample_mode(cfg)
    n = cfg["evaluation"]["top_n"]
    p, st = cfg["paths"]["processed"], cfg["state"]

    r = pd.read_parquet(p / f"{st}_ranking.parquet")
    model = json.loads((p / f"{st}_site_model.json").read_text())
    info = json.loads((p / f"{st}_model.json").read_text())
    before = pd.read_parquet(p / f"{st}_crash_sites_before.parquet",
                             columns=["Source", "Severity", "Start_Time", "site_id"])
    after = pd.read_parquet(p / f"{st}_crash_sites_after.parquet",
                            columns=["Source", "Severity", "Start_Time", "site_id"])
    proj = make_projection(cfg["state_bbox"][st])

    years_before = info["years"]
    a0, a1 = cfg["periods"]["after"]
    years_after = (pd.Timestamp(a1 + 1, 1, 1) - pd.Timestamp(a0, 1, 1)).days / 365.25

    r["flagged"] = E.continuity_flag(before, r.index, pd.Timestamp(cfg["periods"]["before"][1], 1, 1),
                                     pd.Timestamp(info["first"]),
                                     cfg["evaluation"]["continuity_threshold"],
                                     cfg["evaluation"]["continuity_min_rate"])
    r["after_total"] = E.after_counts(after, r.index, cfg["severity"]["groups"]["major"],
                                      cfg["severity"]["major_weight"])["total"]

    eb_ids = r.index[r["rank_eb"] <= n]
    raw_ids = r.index[r["rank_raw"] <= n]
    log.info("EB top %d: %d with a data warning", n, int(r.loc[eb_ids, "flagged"].sum()))

    maps.top50_map(r, eb_ids, raw_ids, model["radius"], model["cell_m"], proj,
                   years_before, years_after, cfg["paths"]["maps"] / "top50_map.html")
    sites = pd.read_parquet(p / f"{st}_sites.parquet", columns=["lat", "lng", "n_before"])
    maps.plot_top50_static(r, eb_ids, raw_ids, sites, LA_ZOOM,
                           cfg["paths"]["figures"] / "15_top50_map.png")

    out = cfg["paths"]["rankings"] / "top50_final.csv"
    r.loc[eb_ids, FINAL_COLS].sort_values("rank_eb").rename(
        columns={"after_total": "after_total_2020_21_evaluation_only"}).to_csv(out)
    log.info("wrote %s, top50_map.html and 15_top50_map.png", out.name)


if __name__ == "__main__":
    main()
