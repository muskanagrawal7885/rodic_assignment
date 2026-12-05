"""Phase 8: one-page sheets for the top sites of the EB ranking.

Outputs (outputs/site_reports/)
  site_01_<name>.pdf / .png   one A4 page per site (PNG = preview)
  top_sites.pdf               all sheets in one file

Usage:  python scripts/site_reports.py [--n 3]
"""
import argparse
import json
import logging
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402

from src import evaluation as E  # noqa: E402
from src import ranking as R  # noqa: E402
from src import reports  # noqa: E402
from src.config import load_config  # noqa: E402
from src.log import setup_logging  # noqa: E402
from src.sites import make_projection  # noqa: E402

log = logging.getLogger("site_reports")
DETAIL = ["ID", "Start_Lat", "Start_Lng", "Severity", "Source", "Start_Time", "Hour", "DayOfWeek",
          "Weather_Condition", "Sunrise_Sunset", "Street_norm"]
NEARBY_DEG = 0.008   # about 900 m: enough to show the road shapes around a site


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=3, help="number of top sites")
    args = parser.parse_args()

    setup_logging()
    cfg = load_config()
    R.refuse_sample_mode(cfg)
    p, st = cfg["paths"]["processed"], cfg["state"]
    out_dir = cfg["paths"]["site_reports"]
    out_dir.mkdir(parents=True, exist_ok=True)
    major_levels = cfg["severity"]["groups"]["major"]

    r = pd.read_parquet(p / f"{st}_ranking.parquet")
    model = json.loads((p / f"{st}_site_model.json").read_text())
    info = json.loads((p / f"{st}_model.json").read_text())
    proj = make_projection(cfg["state_bbox"][st])
    years_before = info["years"]
    a0, a1 = cfg["periods"]["after"]
    years_after = (pd.Timestamp(a1 + 1, 1, 1) - pd.Timestamp(a0, 1, 1)).days / 365.25

    b_sites = pd.read_parquet(p / f"{st}_crash_sites_before.parquet",
                              columns=["ID", "Source", "Severity", "Start_Time", "site_id", "site_type"])
    a_sites = pd.read_parquet(p / f"{st}_crash_sites_after.parquet",
                              columns=["Source", "Severity", "Start_Time", "site_id"])
    clean = pd.read_parquet(p / f"{st}_clean.parquet", columns=DETAIL + ["period"])
    before = clean[clean["period"] == "before"].drop(columns="period")
    before = before.merge(b_sites[["ID", "site_id", "site_type"]], on="ID", how="left")

    last_year, first = pd.Timestamp(cfg["periods"]["before"][1], 1, 1), pd.Timestamp(info["first"])
    flags = E.continuity_flag(b_sites, r.index, last_year, first, cfg["evaluation"]["continuity_threshold"],
                              cfg["evaluation"]["continuity_min_rate"])
    n_last, early_rate = E.last_year_rates(b_sites, r.index, last_year, first)
    _, src_growth = E.source_trend(b_sites, a_sites, r.index, years_before, years_after)
    after_n = a_sites.dropna(subset=["site_id"])["site_id"].value_counts()

    # what similar sites look like, for the comparison panel
    refs = {kind: reports.profile(g, major_levels) for kind, g in before.dropna(subset=["site_type"])
            .groupby("site_type")}

    top = r[r["rank_eb"] <= args.n].sort_values("rank_eb")
    quarters = pd.period_range(f"{info['first'][:4]}Q1", f"{a1}Q4", freq="Q")
    with PdfPages(out_dir / "top_sites.pdf") as combined:
        for sid, site in top.iterrows():
            site = site.copy()
            site["before_per_year"] = site["n_before"] / years_before
            site["after_per_year"] = after_n.get(sid, 0) / years_after
            crashes = before[before["site_id"] == sid]
            near = before[(before["Start_Lat"] - site["lat"]).abs().lt(NEARBY_DEG)
                          & (before["Start_Lng"] - site["lng"]).abs().lt(NEARBY_DEG)
                          & before["site_id"].ne(sid)]
            both = pd.concat([b_sites.loc[b_sites["site_id"] == sid, ["Source", "Start_Time"]],
                              a_sites.loc[a_sites["site_id"] == sid, ["Source", "Start_Time"]]])
            quarterly = (pd.crosstab(both["Start_Time"].dt.to_period("Q"), both["Source"].astype(str))
                         .reindex(quarters, fill_value=0))

            fig = reports.site_sheet(sid, site, crashes, near, quarterly, refs[site["site_type"]], proj,
                                     model["radius"], model["cell_m"], major_levels, years_before,
                                     bool(flags.loc[sid]), n_last[sid] / early_rate[sid], st, src_growth)
            name = f"site_{site['rank_eb']:02.0f}_{slug(site['roads'])}"
            fig.savefig(out_dir / f"{name}.pdf")
            fig.savefig(out_dir / f"{name}.png", dpi=110)
            combined.savefig(fig)
            plt.close(fig)
            log.info("wrote %s (%d crashes)", name, len(crashes))


if __name__ == "__main__":
    main()
