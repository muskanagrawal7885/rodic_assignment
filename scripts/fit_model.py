"""Phase 4: expected-crash model, Poisson vs negative binomial.

Uses the Phase 3 site table (before period only, one row per site).

  1. Poisson vs NB, each fitted ordinary and zero-truncated, pooled and per
     site type. 20% of sites held out for a predictive comparison.
  2. Split check inside the before period: priors fitted on 2016-03..2017
     must predict each site's 2018-2019 count. Sets alpha (how hard EB
     shrinks) per site type. 2020-2021 is never touched here.
  3. Binomial vs beta-binomial for the share of major crashes.

Outputs
  data/processed/<STATE>_site_expected.parquet   per site: mu, alpha, p_major_prior, m_major
  data/processed/<STATE>_model.json              coefficients, alphas, years, chosen prior
  outputs/model/*.csv, summary.md
  outputs/figures/10_count_frequencies.png, 11_calibration.png, 12_split_check.png

Usage:  python scripts/fit_model.py
"""
import json
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src import model as M  # noqa: E402
from src.config import load_config  # noqa: E402
from src.log import setup_logging  # noqa: E402

log = logging.getLogger("fit_model")
TYPES = ["interchange", "intersection", "freeway_segment", "street_segment"]
COLOURS = {"interchange": "#9467bd", "intersection": "#d62728",
           "freeway_segment": "#ff7f0e", "street_segment": "#1f77b4"}
BIN_LABELS = [f"{lo}" if lo == hi else (f"{lo}+" if np.isinf(hi) else f"{lo}-{hi}")
              for lo, hi in M.FREQ_BINS]
PRIORS = {"eb_ordinary_nb": False, "eb_truncated_nb": True}   # name -> truncated?


# ------------------------------------------------------------------ inputs

def load_inputs(cfg):
    processed = cfg["paths"]["processed"]
    state = cfg["state"]
    path = processed / f"{state}_sites.parquet"
    if not path.exists():
        sys.exit(f"{path.name} not found - run scripts/build_sites.py first")
    t = M.prepare(pd.read_parquet(path))
    crashes = pd.read_parquet(processed / f"{state}_crash_sites_before.parquet",
                              columns=["site_id", "Start_Time"])
    return t, crashes.dropna(subset=["site_id"])


def years_between(start, end):
    return (end - start).days / 365.25


def before_window(cfg, crashes):
    """The CA data start on 2016-03-22, not 1 January: count real years."""
    first = crashes["Start_Time"].min().normalize()
    end = pd.Timestamp(cfg["periods"]["before"][1] + 1, 1, 1)
    return first, end


# --------------------------------------------------------- 1. model fits

def fit_all(t, cfg, years, train):
    preds = cfg["model"]["allowed_predictors"]
    min_sites = cfg["model"]["min_level_sites"]
    scopes = {"pooled": (np.ones(len(t), bool), preds)}
    for kind in TYPES:
        scopes[kind] = ((t["site_type"] == kind).to_numpy(), [p for p in preds if p != "site_type"])

    rows, fits = [], {}
    for scope, (mask, p) in scopes.items():
        t0 = time.time()
        sub = t[mask]
        X = M.design_matrix(sub, p, min_sites)
        r, f = M.fit_scope(sub, X, years, train[mask])
        rows += [{"scope": scope, **row} for row in r]
        fits[scope] = (sub, X, f)
        log.info("%s: %d sites, %d columns, %.0f s", scope, len(sub), X.shape[1], time.time() - t0)
    return pd.DataFrame(rows), fits


def lr_tests(comp):
    out = []
    ok = comp[~comp["failed"]]
    for (scope, truncated), g in ok.groupby(["scope", "truncated"], sort=False):
        ll = g.set_index("family")["loglik"]
        if len(ll) < 2:
            continue
        lr, p = M.lr_test_alpha(ll["poisson"], ll["negative_binomial"])
        out.append({"scope": scope, "truncated": truncated, "lr_statistic": lr, "p_value": p})
    return pd.DataFrame(out)


def pooled_vs_per_type(comp):
    ok = comp[~comp["failed"]]
    rows = []
    for (family, truncated), g in ok.groupby(["family", "truncated"]):
        a = g.set_index("scope")["aic"]
        if "pooled" in a and all(k in a for k in TYPES):
            rows.append({"family": family, "truncated": truncated,
                         "aic_pooled": a["pooled"], "aic_per_type_total": a[TYPES].sum()})
    return pd.DataFrame(rows)


# --------------------------------------------------- 2. split validation

def split_check(t, crashes, cfg, first, split, end):
    """Priors from [first, split) predict counts in [split, end), per site type."""
    is_first = (crashes["Start_Time"] < split).to_numpy()
    n_first = crashes.loc[is_first, "site_id"].value_counts().reindex(t.index, fill_value=0)
    n_second = crashes.loc[~is_first, "site_id"].value_counts().reindex(t.index, fill_value=0)
    y1, y2 = years_between(first, split), years_between(split, end)
    preds = [p for p in cfg["model"]["allowed_predictors"] if p != "site_type"]

    tables, rtm = [], []
    for kind in TYPES:
        mask = (t["site_type"] == kind).to_numpy()
        sub = t[mask]
        X = M.design_matrix(sub, preds, cfg["model"]["min_level_sites"])
        scaled, ks, kf, stats = M.split_validation(n_first[mask].to_numpy(), n_second[mask].to_numpy(),
                                                   X, y1, y2)
        tables.append(stats.assign(site_type=kind))
        # regression to the mean: sites grouped by their first-part count
        bins = pd.cut(kf, [0, 1, 2, 3, 5, 10, 20, 50, np.inf],
                      labels=["1", "2", "3", "4-5", "6-10", "11-20", "21-50", "51+"])
        d = pd.DataFrame({"first_part": bins, "observed_second": ks, **scaled})
        g = d.groupby("first_part", observed=True).mean()
        g.insert(0, "sites", d.groupby("first_part", observed=True).size())
        rtm.append(g.reset_index().assign(site_type=kind))
        log.info("split check %s done", kind)
    stats = pd.concat(tables)[["site_type", "method", "sites", "alpha", "scale",
                               "mean_poisson_deviance", "spearman"]]
    return stats, pd.concat(rtm), (y1, y2)


def split_totals(split_stats):
    s = split_stats.assign(total_deviance=split_stats["mean_poisson_deviance"] * split_stats["sites"])
    return s.groupby("method", sort=False)["total_deviance"].sum()


def calibrated_alphas(split_stats):
    s = split_stats[split_stats["method"] == "eb_calibrated_alpha"]
    return s.set_index("site_type")["alpha"].to_dict()


# ---------------------------------------------------------- per-site output

def per_site(t, fits, years, alpha_cal):
    """mu from the ordinary NB per site type; alpha calibrated on the split
    check. The ML alphas and the truncated fit are kept for comparison."""
    parts = []
    for kind in TYPES:
        sub, X, f = fits[kind]
        off = np.full(len(sub), np.log(years))
        cols = {}
        for name, truncated in PRIORS.items():
            res = f["negative_binomial", truncated]
            short = "ztnb" if truncated else "nb"
            cols[f"mu_{short}"] = M.mean_untruncated(res, X, off) if res else np.nan
            cols[f"alpha_{short}"] = M.alpha_of(res, X) if res else np.nan
        cols["mu_poisson"] = M.mean_untruncated(f["poisson", False], X, off)
        cols["alpha"] = alpha_cal[kind]
        parts.append(pd.DataFrame(cols, index=sub.index))
    out = pd.concat(parts).loc[t.index]
    out["mu_before"] = out["mu_nb"]
    out["mu_per_year"] = out["mu_before"] / years
    return out


def frequency_table(t, fits, years):
    """Observed number of sites per count bin vs what each model expects
    (every model conditioned on K >= 1, so all are on the same footing)."""
    rows = []
    for kind in TYPES:
        sub, X, f = fits[kind]
        off = np.full(len(sub), np.log(years))
        y = sub["n_before"].to_numpy()
        row = {"observed_sites": M.observed_frequencies(y)}
        for (family, truncated), res in f.items():
            if res is None:
                continue
            name = ("zt_" if truncated else "") + ("nb" if family == "negative_binomial" else "poisson")
            row[name] = M.expected_frequencies(M.mean_untruncated(res, X, off), M.alpha_of(res, X))
        df = pd.DataFrame(row).round(1)
        df.insert(0, "crashes", BIN_LABELS)
        df.insert(0, "site_type", kind)
        rows.append(df)
    return pd.concat(rows, ignore_index=True)


def calibration_table(t, est):
    """Observed vs predicted mean count (ordinary NB mu) by decile of mu."""
    rows = []
    for kind in TYPES:
        e = est[t["site_type"] == kind]
        d = pd.DataFrame({"obs": t.loc[e.index, "n_before"].to_numpy(), "pred": e["mu_before"].to_numpy()})
        # bins on the prediction only. Many sites share one prediction (all
        # shares 0), so tied bins are merged; splitting ties by row order
        # would sort them by the observed count, which the table is sorted by.
        d["decile"] = pd.qcut(d["pred"], 10, labels=False, duplicates="drop") + 1
        g = d.groupby("decile").agg(sites=("obs", "size"), observed_mean=("obs", "mean"),
                                    predicted_mean=("pred", "mean"))
        rows.append(g.reset_index().assign(site_type=kind))
    return pd.concat(rows)


def coefficient_table(fits):
    """Coefficients of the ordinary models (the ones mu comes from)."""
    rows = []
    for kind in TYPES:
        _, X, f = fits[kind]
        for family in M.MODELS:
            res = f[family, False]
            if res is None:
                continue
            names = list(X.columns) + (["alpha"] if family == "negative_binomial" else [])
            for name, b, se in zip(names, np.asarray(res.params), np.asarray(res.bse)):
                rows.append({"site_type": kind, "family": family, "term": name, "coef": b, "se": se,
                             "rate_ratio": np.exp(b) if name not in ("const", "alpha") else np.nan})
    return pd.DataFrame(rows)


# --------------------------------------------------------- 3. severity

def fit_severity(t, cfg):
    preds = [p for p in cfg["model"]["allowed_predictors"] if p != "site_type"]
    preds += cfg["model"]["severity_controls"]
    rows, parts = [], []
    for kind in TYPES:
        sub = t[t["site_type"] == kind]
        X = M.design_matrix(sub, preds, cfg["model"]["min_level_sites"])
        k, n = sub["n_major"].to_numpy(), sub["n_before"].to_numpy()
        r = M.fit_major_share(k, n, X)
        if r["m_at_bound"]:
            log.warning("%s: beta-binomial m at its upper bound (binomial is enough)", kind)
        rows.append({"site_type": kind, "sites": len(sub), "observed_major_share": k.sum() / n.sum(),
                     "predicted_major_share": (r["p"] * n).sum() / n.sum(),
                     "m_prior_strength": r["m"], "ll_binomial": r["ll_binomial"],
                     "ll_betabinomial": r["ll_betabinomial"], "lr_statistic": r["lr"],
                     "p_value": r["p_value"],
                     "source2_coef": r["glm"].params.get("share_source2", np.nan)})
        parts.append(pd.DataFrame({"p_major_prior": r["p"], "m_major": r["m"]}, index=sub.index))
    return pd.DataFrame(rows), pd.concat(parts).loc[t.index]


# ------------------------------------------------------------- figures

def plot_frequencies(freq, out_path):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
    x = np.arange(len(BIN_LABELS))
    styles = {"zt_poisson": ("o-", "#d62728", "zero-truncated Poisson"),
              "zt_nb": ("s-", "#1f77b4", "zero-truncated NB"),
              "nb": ("^--", "#2ca02c", "ordinary NB (given K>=1)")}
    for ax, kind in zip(axes.flat, TYPES):
        f = freq[freq["site_type"] == kind]
        ax.bar(x, f["observed_sites"], color="#bbbbbb", label="observed")
        for col, (marker, colour, label) in styles.items():
            if col in f:
                ax.plot(x, f[col].clip(lower=0.5), marker, color=colour, label=label, ms=4)
        ax.set_yscale("log")
        ax.set_ylim(bottom=0.5)
        ax.set_title(kind)
        ax.set_xticks(x, BIN_LABELS, rotation=45)
    axes[0, 0].legend(fontsize=7)
    for ax in axes[:, 0]:
        ax.set_ylabel("number of sites (log)")
    for ax in axes[1]:
        ax.set_xlabel("before-period crashes at the site")
    fig.suptitle("Observed vs expected number of sites by crash count")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_calibration(cal, out_path):
    fig, ax = plt.subplots(figsize=(6, 6))
    for kind, g in cal.groupby("site_type"):
        ax.plot(g["predicted_mean"], g["observed_mean"], "o-", color=COLOURS[kind], label=kind)
    vals = cal[["predicted_mean", "observed_mean"]].to_numpy()
    lim = [vals.min() * 0.8, vals.max() * 1.2]
    ax.plot(lim, lim, "k--", lw=1, label="perfect")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("predicted mean crashes per site (bins of the prediction)")
    ax.set_ylabel("observed mean crashes, same bin")
    ax.set_title("Calibration of the chosen model")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_split_check(rtm, out_path):
    fig, axes = plt.subplots(1, 4, figsize=(15, 4), sharey=False)
    styles = {"raw_count": ("k:", "raw count (no shrinkage)"),
              "eb_ordinary_nb": ("s-", "EB, ordinary NB (ML alpha)"),
              "eb_truncated_nb": ("^-", "EB, truncated NB"),
              "eb_calibrated_alpha": ("D-", "EB, calibrated alpha")}
    for ax, kind in zip(axes, TYPES):
        g = rtm[rtm["site_type"] == kind]
        x = np.arange(len(g))
        ax.bar(x, g["observed_second"], color="#cccccc", label="observed 2018-19")
        for col, (style, label) in styles.items():
            if col in g:
                ax.plot(x, g[col], style, label=label, ms=4)
        ax.set_xticks(x, g["first_part"], rotation=45)
        ax.set_yscale("log")
        ax.set_title(kind)
        ax.set_xlabel("crashes 2016-03..2017")
    axes[0].set_ylabel("mean crashes 2018-2019 per site")
    axes[0].legend(fontsize=7)
    fig.suptitle("Regression to the mean: which prediction matches the next two years?")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


# ------------------------------------------------------------- summary

def fmt(df, digits=3):
    return df.to_markdown(index=False, floatfmt=f".{digits}f")


def summary_md(cfg, info, comp, lr, aic, split_stats, totals, prior, freq, sev, est, t):
    cols = ["scope", "family", "truncated", "params", "loglik", "aic", "alpha", "degenerate",
            "median_mu", "pearson_dispersion", "heldout_loglik_per_site"]
    by_type = est.join(t[["site_type", "n_before"]]).groupby("site_type").agg(
        sites=("n_before", "size"), mean_observed=("n_before", "mean"),
        mean_mu=("mu_before", "mean"), alpha_ml=("alpha_nb", "first"),
        alpha_used=("alpha", "first")).reset_index()
    return "\n".join([
        f"# Expected-crash model - {cfg['state']}", "",
        f"- before period: {info['first']} to {info['end']} = **{info['years']:.2f} years** "
        "(offset log(years))",
        f"- sites: {len(t):,}; held out for the predictive comparison: "
        f"{cfg['model']['holdout_frac']:.0%} (seed {cfg['random_seed']})",
        f"- split check: {info['first']} to {info['split']} ({info['y1']:.2f} y) predicts "
        f"{info['split']} to {info['end']} ({info['y2']:.2f} y)",
        f"- **prior used for EB (Phase 5): {prior}**", "",
        "## 1. Poisson vs NB (all fits)", "", fmt(comp[[c for c in cols if c in comp]]), "",
        "degenerate = alpha above 1000: the truncated NB has run to the limit where only "
        "alpha*mu is identified (docs/phase4_model.md).", "",
        "## Overdispersion: LR test of alpha = 0", "", fmt(lr, 4), "",
        "## Pooled vs one model per site type (AIC, lower is better)", "", fmt(aic, 0), "",
        "## Observed vs expected number of sites", "", fmt(freq, 1), "",
        "## 2. Split check inside the before period", "", fmt(split_stats), "",
        "Total deviance (lower is better): " + ", ".join(f"{k} {v:,.0f}" for k, v in totals.items()), "",
        "## Expected crashes by site type (used in Phase 5)", "", fmt(by_type), "",
        "alpha_ml: maximum likelihood (fitted without zero-crash sites, so biased). "
        "alpha_used: calibrated on the split check.", "",
        "## 3. Share of major crashes: binomial vs beta-binomial", "", fmt(sev), "",
        "m_prior_strength: the Beta prior is worth m crashes in Phase 5, "
        "p_post = (m * p_prior + k_major) / (m + k_total).",
    ])


def main():
    setup_logging()
    cfg = load_config()
    if cfg["loading"].get("sample_frac"):
        log.warning("SAMPLE MODE: alpha and m are distorted by thinning; do not use for ranking")
    state = cfg["state"]
    processed = cfg["paths"]["processed"]
    out_dir = cfg["paths"]["outputs"] / "model"
    out_dir.mkdir(parents=True, exist_ok=True)

    t, crashes = load_inputs(cfg)
    first, end = before_window(cfg, crashes)
    years = years_between(first, end)
    split = pd.Timestamp(cfg["model"]["split_check_date"])
    log.info("%d sites, before period %.2f years", len(t), years)

    rng = np.random.default_rng(cfg["random_seed"])
    train = rng.random(len(t)) >= cfg["model"]["holdout_frac"]

    comp, fits = fit_all(t, cfg, years, train)
    lr = lr_tests(comp)
    aic = pooled_vs_per_type(comp)
    split_stats, rtm, (y1, y2) = split_check(t, crashes, cfg, first, split, end)
    totals = split_totals(split_stats)
    alpha_cal = calibrated_alphas(split_stats)
    prior = "ordinary NB mu, alpha calibrated on the split check"
    log.info("calibrated alpha: %s", alpha_cal)

    est = per_site(t, fits, years, alpha_cal)
    sev, sev_site = fit_severity(t, cfg)
    freq = frequency_table(t, fits, years)
    cal = calibration_table(t, est)
    coef = coefficient_table(fits)

    out = t[["site_type", "n_before", "n_minor", "n_major"]].join(est).join(sev_site)
    out.to_parquet(processed / f"{state}_site_expected.parquet")
    info = {"first": str(first.date()), "end": str((end - pd.Timedelta(days=1)).date()),
            "split": str(split.date()), "years": years, "y1": y1, "y2": y2}
    nb_coef = coef[coef["family"] == "negative_binomial"]
    (processed / f"{state}_model.json").write_text(json.dumps({
        **info, "prior": prior,
        "alpha": alpha_cal,
        "alpha_ml": est.join(t["site_type"]).groupby("site_type")["alpha_nb"].first().to_dict(),
        "m_major": sev.set_index("site_type")["m_prior_strength"].to_dict(),
        "coefficients": {k: dict(zip(g["term"], g["coef"])) for k, g in nb_coef.groupby("site_type")},
    }, indent=2))

    for name, df in [("comparison", comp), ("lr_tests", lr), ("pooled_vs_per_type", aic),
                     ("split_check", split_stats), ("split_check_by_count", rtm),
                     ("coefficients", coef), ("frequencies", freq),
                     ("calibration", cal), ("severity", sev)]:
        df.to_csv(out_dir / f"{name}.csv", index=False)

    figs = cfg["paths"]["figures"]
    plot_frequencies(freq, figs / "10_count_frequencies.png")
    plot_calibration(cal, figs / "11_calibration.png")
    plot_split_check(rtm, figs / "12_split_check.png")

    text = summary_md(cfg, info, comp, lr, aic, split_stats, totals, prior, freq, sev, est, t)
    (out_dir / "summary.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
