"""Phase 5: rank sites by Empirical Bayes, with extra weight on major crashes.

Uses only the before period (2016-2019): Phase 4's expected values and the
before-period counts. 2020-2021 is not read here; it is for Phase 6.

Outputs
  data/processed/<STATE>_ranking.parquet      every site: EB, score, both ranks
  outputs/rankings/top50_eb.csv, top50_raw.csv
  outputs/rankings/sensitivity.csv            overlap of top-50 lists under other choices
  outputs/rankings/summary.md

Usage:  python scripts/rank_sites.py
"""
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src import model as M  # noqa: E402
from src import ranking as R  # noqa: E402
from src.config import load_config  # noqa: E402
from src.log import setup_logging  # noqa: E402

log = logging.getLogger("rank_sites")
SHOW = ["rank_eb", "rank_raw", "site_type", "roads", "city", "n_before", "n_major",
        "mu_before", "w", "eb_total", "p_major_post", "score", "prob_above_expected"]


def load(cfg):
    processed = cfg["paths"]["processed"]
    state = cfg["state"]
    paths = [processed / f"{state}_site_expected.parquet", processed / f"{state}_sites.parquet",
             processed / f"{state}_model.json"]
    for p in paths:
        if not p.exists():
            sys.exit(f"{p.name} not found - run scripts/fit_model.py first")
    s = pd.read_parquet(paths[0])
    names = pd.read_parquet(paths[1])[["roads", "city", "county", "lat", "lng",
                                       "share_junction", "share_traffic_signal", "share_stop",
                                       "n_source2"]]
    info = json.loads(paths[2].read_text())
    return s.join(names), info


def build_ranking(s, weight):
    r = s.join(R.eb_scores(s, weight))
    r.index.name = "site_id"
    r["rank_eb"] = R.rank_by(r, "score")
    r["rank_raw"] = R.rank_by(r, "n_before")
    return r.sort_values("rank_eb")


def mu_without_crash_flags(s, years, min_sites):
    """mu from site type and road class only.

    The main model also uses shares like 'share of crashes flagged Stop',
    which are computed from the same crashes the model predicts (noisy for
    small sites, and partly circular). This refit leaves them out.
    """
    t = M.prepare(s[["site_type", "n_before", "n_source2", "roads"]])
    mu = pd.Series(np.nan, index=s.index)
    for kind, sub in t.groupby("site_type"):
        X = M.design_matrix(sub, ["road_class"], min_sites)
        off = np.full(len(sub), np.log(years))
        res = M.fit_counts(sub["n_before"].to_numpy(), X, off, "negative_binomial", truncated=False)
        mu.loc[sub.index] = M.mean_untruncated(res, X, off)
    return mu


def sensitivity(s, main_top, raw_top, cfg, n, years):
    """How much the top-n changes under other reasonable choices."""
    rows = []

    def add(name, top):
        rows.append({"variant": name, f"overlap_with_main_top{n}": R.overlap(top, main_top),
                     f"overlap_with_raw_top{n}": R.overlap(top, raw_top)})

    for w in cfg["severity"]["sensitivity_weights"]:
        add(f"major weight {w:g}", R.top_n(s.join(R.eb_scores(s, w)), "score", n))
    w = cfg["severity"]["major_weight"]
    add("ML alpha instead of calibrated", R.top_n(s.join(R.eb_scores(s, w, "alpha_nb")), "score", n))
    s_plain = s.assign(mu_before=mu_without_crash_flags(s, years, cfg["model"]["min_level_sites"]))
    add("mu without crash-flag shares (type + road class)", R.top_n(s_plain.join(R.eb_scores(s_plain, w)), "score", n))
    eb = s.join(R.eb_scores(s, w))
    add("rank by EB_total (not excess)", R.top_n(eb, "eb_total", n))
    add("rank by EB minor + W*major (not excess)",
        R.top_n(eb.assign(v=eb["eb_minor"] + w * eb["eb_major"]), "v", n))
    add(f"raw weighted count (minor + {w:g}*major)",
        R.top_n(s.assign(v=s["n_minor"] + w * s["n_major"]), "v", n))
    return pd.DataFrame(rows)


def fmt(df, digits=2, index=False):
    return df.to_markdown(index=index, floatfmt=f".{digits}f")


def summary_md(cfg, info, r, sens, n):
    top_eb = r[r["rank_eb"] <= n]
    top_raw = r[r["rank_raw"] <= n]
    both = R.overlap(top_eb.index, top_raw.index)
    comp = pd.DataFrame({
        f"EB top {n}": top_eb["site_type"].value_counts(),
        f"raw top {n}": top_raw["site_type"].value_counts(),
    }).fillna(0).astype(int)

    only_eb = top_eb[top_eb["rank_raw"] > n].sort_values("rank_eb")
    only_raw = top_raw[top_raw["rank_eb"] > n].sort_values("rank_raw")
    cols = ["rank_eb", "rank_raw", "site_type", "roads", "city", "n_before", "n_major",
            "mu_before", "eb_total", "score"]

    # sites whose expected value is unusually low for their type: mu comes
    # from crash-flag shares (e.g. share_stop), so these lean on the model
    low_mu = r.groupby("site_type")["mu_before"].transform(lambda m: m.quantile(0.1))
    odd = top_eb[top_eb["mu_before"] <= low_mu.loc[top_eb.index]]

    # step by step from the raw count to the final score
    w = cfg["severity"]["major_weight"]
    one = r.drop(columns=R.eb_scores(r, w).columns).join(R.eb_scores(r, 1.0))
    steps = pd.DataFrame([
        {"ranking": "raw count", "overlap_with_raw": n},
        {"ranking": "EB estimate (shrinkage only)",
         "overlap_with_raw": R.overlap(R.top_n(r, "eb_total", n), top_raw.index)},
        {"ranking": "EB minus expected (excess), weight 1",
         "overlap_with_raw": R.overlap(R.top_n(one, "score", n), top_raw.index)},
        {"ranking": f"excess, major weight {w:g} (final)", "overlap_with_raw": both},
    ])
    w_top = top_eb["w"]
    major_raw = (top_raw["n_major"] / top_raw["n_before"]).mean()
    major_eb = (top_eb["n_major"] / top_eb["n_before"]).mean()
    return "\n".join([
        f"# EB ranking - {cfg['state']}", "",
        f"- before period {info['first']} to {info['end']} ({info['years']:.2f} years); "
        "2020-2021 not used",
        f"- score = excess_minor + {w:g} x excess_major (crashes over the before period)",
        f"- alpha per site type (calibrated, Phase 4): "
        + ", ".join(f"{k} {v:.3g}" for k, v in info["alpha"].items()),
        f"- **EB top {n} and raw-count top {n} share {both} sites**", "",
        f"## EB top {n}", "", fmt(top_eb[SHOW].reset_index()), "",
        "w = weight on the model's expected value; eb_total = EB estimate of crashes in the "
        "before period; prob_above_expected = P(true mean > mu).", "",
        "## What makes the two lists differ", "", fmt(steps, 0), "",
        f"- weight on the expected value in the EB top {n}: {w_top.min():.2f}-{w_top.max():.2f}, "
        "so EB trusts these sites' own counts and shrinkage changes little at the top",
        f"- mean major share: EB top {n} {major_eb:.2f}, raw top {n} {major_raw:.2f}", "",
        "## Site types in each list", "", fmt(comp, 0, index=True), "",
        f"## In the EB top {n} but not the raw top {n}", "", fmt(only_eb[cols].reset_index()), "",
        f"## In the raw top {n} but not the EB top {n}", "", fmt(only_raw[cols].reset_index()), "",
        f"## Sensitivity of the top {n}", "", fmt(sens, 0), "",
        f"## Top-{n} sites with an expected value in the lowest 10% for their type", "",
        f"{len(odd)} sites. Their attributes (crash-flag shares) predict few crashes, so part "
        "of their excess comes from the model; check these in the site sheets (Phase 8).", "",
        fmt(odd[["rank_eb", "site_type", "roads", "n_before", "mu_before", "share_stop",
                 "share_traffic_signal", "share_junction"]].reset_index()) if len(odd) else "",
    ])


def main():
    setup_logging()
    cfg = load_config()
    R.refuse_sample_mode(cfg)
    n = cfg["evaluation"]["top_n"]
    out_dir = cfg["paths"]["rankings"]
    out_dir.mkdir(parents=True, exist_ok=True)

    s, info = load(cfg)
    r = build_ranking(s, cfg["severity"]["major_weight"])
    top_eb = r.index[r["rank_eb"] <= n]
    top_raw = r.index[r["rank_raw"] <= n]
    log.info("EB top %d vs raw top %d: %d sites in common", n, n, R.overlap(top_eb, top_raw))

    sens = sensitivity(s, top_eb, top_raw, cfg, n, info["years"])

    years = info["years"]
    for col in ["eb_total", "eb_major", "score", "mu_before"]:
        r[f"{col}_per_year"] = r[col] / years
    r.to_parquet(cfg["paths"]["processed"] / f"{cfg['state']}_ranking.parquet")
    r.loc[top_eb].to_csv(out_dir / "top50_eb.csv")
    r.loc[top_raw].sort_values("rank_raw").to_csv(out_dir / "top50_raw.csv")
    sens.to_csv(out_dir / "sensitivity.csv", index=False)

    text = summary_md(cfg, info, r, sens, n)
    (out_dir / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
