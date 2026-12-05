"""Phase 4: how many crashes should we expect at a site like this one?

Everything here uses before-period data only, one row per site.

1. Crash count. Zero-truncated Poisson vs zero-truncated negative binomial
   (NB2, Var = mu + alpha * mu^2). A site only exists because it had a crash,
   so a count of 0 can never be seen and the likelihood has to be the
   truncated one: P(K = k | K >= 1) = P(K = k) / (1 - P(K = 0)).
   The fitted mu = exp(x'b + log(years)) is the mean of the UNtruncated
   distribution, i.e. the average for sites with these attributes, counting
   the similar places that happened to have no crash. That is the prior mean
   Empirical Bayes needs (Phase 5).

2. Share of major crashes (severity 3-4) given the count. Binomial vs
   beta-binomial. Because this model is conditional on the count, it is not
   affected by the zero truncation: sites are selected on the total, not on
   how the total splits.
"""
import logging
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import optimize, stats
from scipy.special import betaln
from statsmodels.discrete.truncated_model import (TruncatedLFNegativeBinomialP,
                                                   TruncatedLFPoisson)
from statsmodels.tools.sm_exceptions import HessianInversionWarning

from src.eb import eb_mean
from src.sites import FREEWAY_RE

log = logging.getLogger(__name__)

CATEGORICAL = ("site_type", "road_class")
# (truncated class, ordinary class) per family
MODELS = {
    "poisson": (TruncatedLFPoisson, sm.Poisson),
    "negative_binomial": (TruncatedLFNegativeBinomialP, sm.NegativeBinomialP),
}
TRUNCATED = (TruncatedLFPoisson, TruncatedLFNegativeBinomialP)
# count bins for the observed-vs-expected frequency table
FREQ_BINS = [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 10), (11, 20),
             (21, 50), (51, 100), (101, np.inf)]


# --------------------------------------------------------------------- data

MAJOR_STREET_RE = r"\b(?:BLVD|AVE|PKWY)$"
LOCAL_STREET_RE = r"\b(?:CT|LN|PL|CIR|WAY|TRL|TER|LOOP|ALY)$"


def road_class(roads):
    """Class of a site's main road, taken from the first name in `roads`.

    Freeways: interstate / numbered route / named freeway (names are partly
    ambiguous, Phase 3, so this is rough). Streets: by suffix, as a stand-in
    for traffic volume, which the data does not have. Boulevards and avenues
    are usually arterials, courts and lanes usually local; this is an
    assumption (README), not a road classification.
    """
    main = roads.fillna("").str.split(" & ").str[0]
    return pd.Series(np.select(
        [main.str.match(r"I-\d"),
         main.str.match(r"(?:US|SR|[A-Z]{2})-\d"),
         main.str.contains(FREEWAY_RE, regex=True),
         main.str.contains(MAJOR_STREET_RE, regex=True),
         main.str.contains(LOCAL_STREET_RE, regex=True)],
        ["interstate", "numbered_route", "named_freeway", "major_street", "local_street"],
        default="street"), index=roads.index)


def prepare(table):
    """Add the derived columns the models use to the Phase 3 site table."""
    t = table.copy()
    if (t["n_before"] < 1).any():
        raise ValueError("every site must have at least one before-period crash")
    t["road_class"] = road_class(t["roads"])
    t["share_source2"] = t["n_source2"] / t["n_before"]
    return t


def predictor_column(name):
    return name if name.startswith("share_") else f"share_{name.lower()}"


def design_matrix(t, predictors, min_level_sites=30):
    """Constant + dummies for categorical predictors + share columns.

    The most common level of a categorical predictor is the baseline. Levels
    with fewer than `min_level_sites` sites are folded into the baseline, and
    columns that do not vary in this subset (e.g. railway share among
    interchanges) are dropped, so every coefficient can be estimated.
    """
    parts = []
    for p in predictors:
        if p in CATEGORICAL:
            d = pd.get_dummies(t[p], prefix=p, dtype=float)
            d = d.loc[:, d.sum() >= min_level_sites]
            if d.shape[1] > 0:
                parts.append(d.drop(columns=d.sum().idxmax()))
        else:
            parts.append(t[[predictor_column(p)]].astype(float))
    X = pd.concat(parts, axis=1) if parts else pd.DataFrame(index=t.index)
    X = X.loc[:, X.std() > 0]
    return sm.add_constant(X, has_constant="add")


# ------------------------------------------------------------ count models

ALPHA_MIN = 1e-6
# A truncated NB whose alpha runs past this has hit the limit where the
# Gamma prior's shape 1/alpha -> 0: mu and alpha are no longer separately
# identified (only alpha*mu is). Seen on the real data, see docs/phase4_model.md.
DEGENERATE_ALPHA = 1e3


def fit_counts(y, X, offset, family, truncated=True):
    """Fit one count model by maximum likelihood. None if the fit blows up.

    L-BFGS with the analytic score: Newton would rebuild a numerical Hessian
    of the truncated likelihood at every step, which takes minutes on 74k
    sites. alpha is bounded at a tiny positive value, so on data that really
    are Poisson the NB fit stops at alpha ~ 0 instead of going negative.
    NB starts from the Poisson solution.
    """
    try:
        with warnings.catch_warnings():
            # degenerate fits have a singular Hessian; reported via the alpha flag
            warnings.simplefilter("ignore", HessianInversionWarning)
            warnings.simplefilter("ignore", RuntimeWarning)
            return _fit_counts(y, X, offset, family, truncated)
    except OverflowError as e:
        log.warning("%s truncated=%s overflowed (%s)", family, truncated, e)
        return None


def _fit_counts(y, X, offset, family, truncated):
    cls = MODELS[family][0 if truncated else 1]
    kw = {"truncation": 0} if truncated else {}
    model = cls(y, X, offset=offset, **kw)
    k = X.shape[1]
    if family == "negative_binomial":
        pois = _fit_counts(y, X, offset, "poisson", truncated)
        start = np.append(np.asarray(pois.params), 0.5)
        bounds = [(None, None)] * k + [(ALPHA_MIN, None)]
    else:
        # log of the mean count, rest 0: a safe start for exp(x'b + offset)
        start = np.zeros(k)
        start[list(X.columns).index("const")] = np.log(np.mean(y)) - np.mean(offset)
        bounds = [(None, None)] * k
    res = model.fit(start_params=start, method="lbfgs", bounds=bounds,
                    maxiter=5000, pgtol=1e-7, disp=0)
    if not res.mle_retvals.get("converged", False):
        log.warning("%s did not converge: %s", cls.__name__, res.mle_retvals.get("message"))
    return res


def coefs(res, X):
    """Regression coefficients without alpha, as a Series named like X."""
    return pd.Series(np.asarray(res.params)[:X.shape[1]], index=X.columns)


def alpha_of(res, X):
    """NB dispersion alpha; 0 for Poisson."""
    params = np.asarray(res.params)
    return float(params[-1]) if len(params) > X.shape[1] else 0.0


def mean_untruncated(res, X, offset):
    return np.exp(np.asarray(X, dtype=float) @ coefs(res, X).to_numpy() + offset)


def count_cdf(k, mu, alpha):
    if alpha == 0:
        return stats.poisson.cdf(k, mu)
    size = 1 / alpha
    return stats.nbinom.cdf(k, size, size / (size + mu))


def truncated_mean_var(mu, alpha):
    """Mean and variance of K given K >= 1."""
    p0 = count_cdf(0, mu, alpha)
    mean = mu / (1 - p0)
    var_full = mu + alpha * mu ** 2
    # E[K^2 | K>=1] = E[K^2] / (1 - p0), since K^2 = 0 when K = 0
    var = (var_full + mu ** 2) / (1 - p0) - mean ** 2
    return mean, var


def expected_frequencies(mu, alpha, bins=FREQ_BINS):
    """Expected number of sites in each count bin under the truncated model."""
    p0 = count_cdf(0, mu, alpha)
    out = []
    for lo, hi in bins:
        upper = 1.0 if np.isinf(hi) else count_cdf(hi, mu, alpha)
        out.append(((upper - count_cdf(lo - 1, mu, alpha)) / (1 - p0)).sum())
    return np.array(out)


def observed_frequencies(y, bins=FREQ_BINS):
    return np.array([((y >= lo) & (y <= hi)).sum() for lo, hi in bins])


def heldout_loglik(res, y, X, offset):
    """Mean log-likelihood per held-out site, with the training parameters."""
    kw = {"truncation": 0} if isinstance(res.model, TRUNCATED) else {}
    model = res.model.__class__(y, X, offset=offset, **kw)
    return float(model.loglikeobs(np.asarray(res.params)).mean())


def lr_test_alpha(ll_poisson, ll_nb):
    """LR test of alpha = 0. alpha sits on the boundary of its range, so the
    reference distribution is a 50:50 mix of 0 and chi2(1): halve the p-value."""
    lr = max(2 * (ll_nb - ll_poisson), 0.0)
    return lr, 0.5 * stats.chi2.sf(lr, 1)


def pearson_dispersion(y, mu, alpha, truncated, n_params):
    """Sum of squared Pearson residuals / df. About 1 if the model's
    variance matches the data; far above 1 = overdispersion it misses."""
    if truncated:
        mean, var = truncated_mean_var(mu, alpha)
    else:
        mean, var = mu, mu + alpha * mu ** 2
    return float(((y - mean) ** 2 / var).sum() / (len(y) - n_params))


def fit_scope(t, X, years, train, families=MODELS, truncations=(True, False)):
    """Count models for one set of sites (pooled, or one site type).

    Returns statistics rows and the full-data fits keyed by
    (family, truncated). Held-out log-likelihood (fit on `train`, scored on
    the rest) compares Poisson with NB within the same likelihood; it is not
    comparable between truncated and ordinary models, because the ordinary
    ones also spend probability on a count of 0, which never occurs.
    """
    y = t["n_before"].to_numpy()
    off = np.full(len(t), np.log(years))
    rows, fits = [], {}
    for family in families:
        for truncated in truncations:
            res = fit_counts(y, X, off, family, truncated)
            fits[family, truncated] = res
            row = {"family": family, "truncated": truncated, "sites": len(y)}
            if res is None:
                rows.append({**row, "failed": True})
                continue
            alpha = alpha_of(res, X)
            mu = mean_untruncated(res, X, off)
            n_par = len(np.asarray(res.params))
            tr = fit_counts(y[train], X[train], off[train], family, truncated)
            rows.append({
                **row, "failed": False, "params": n_par, "loglik": res.llf,
                "aic": res.aic, "bic": res.bic, "alpha": alpha,
                "degenerate": alpha > DEGENERATE_ALPHA, "median_mu": float(np.median(mu)),
                "pearson_dispersion": pearson_dispersion(y, mu, alpha, truncated, n_par),
                "heldout_loglik_per_site": (heldout_loglik(tr, y[~train], X[~train], off[~train])
                                            if tr is not None else np.nan),
                "converged": bool(res.mle_retvals.get("converged", False)),
            })
    return rows, fits


def poisson_deviance(y, pred):
    """Mean Poisson deviance: the usual loss for predicting counts (lower is better)."""
    y = np.asarray(y, dtype=float)
    pred = np.asarray(pred, dtype=float)
    term = np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / pred), 0.0)
    return float(np.mean(2 * (term - (y - pred))))


def split_validation(k_first, k_second, X, years_first, years_second):
    """Which prior shrinks counts the right way? Checked inside the before period.

    Priors are fitted on the first part of the before period, EB is computed
    from that part, and the result has to predict the second part. Only
    sites with >= 1 crash in the first part are used, so the selection is on
    the first part alone. Crash reporting grew over time (Phase 2), so each
    method gets one scale factor c = sum(second) / sum(prediction); only the
    shape of the prediction across sites is compared, not the trend.

    Returns {method: predicted second-part counts} and a stats table.
    """
    keep = k_first >= 1
    kf, ks, Xk = k_first[keep], k_second[keep], X[keep]
    off = np.full(keep.sum(), np.log(years_first))
    preds = {"raw_count": kf.astype(float)}
    alphas = {}
    for name, truncated in (("eb_ordinary_nb", False), ("eb_truncated_nb", True)):
        res = fit_counts(kf, Xk, off, "negative_binomial", truncated)
        if res is None:
            continue
        a = alpha_of(res, Xk)
        alphas[name] = a
        preds[name] = eb_mean(kf, mean_untruncated(res, Xk, off), a)
    pois = fit_counts(kf, Xk, off, "poisson", False)
    preds["poisson_mean_only"] = mean_untruncated(pois, Xk, off)

    def deviance(p):
        return poisson_deviance(ks, p * ks.sum() / p.sum())

    # same mu as the ordinary NB, but alpha chosen to match how much sites
    # really regress to the mean between the two parts
    nb = fit_counts(kf, Xk, off, "negative_binomial", False)
    mu = mean_untruncated(nb, Xk, off)
    grid = np.append(np.geomspace(0.05, 1000, 121), alphas["eb_ordinary_nb"])
    best = min(grid, key=lambda a: deviance(eb_mean(kf, mu, a)))
    alphas["eb_calibrated_alpha"] = float(best)
    preds["eb_calibrated_alpha"] = eb_mean(kf, mu, best)

    rows, scaled = [], {}
    for name, p in preds.items():
        c = ks.sum() / p.sum()
        scaled[name] = c * p
        rows.append({"method": name, "sites": len(kf), "alpha": alphas.get(name, np.nan),
                     "scale": c, "mean_poisson_deviance": deviance(p),
                     "spearman": stats.spearmanr(p, ks).statistic})
    return scaled, ks, kf, pd.DataFrame(rows)


# --------------------------------------------------------- severity share

def fit_major_share(k, n, X):
    """Binomial GLM for the major share, then beta-binomial around it.

    Step 1: logit GLM gives each site's expected major share p.
    Step 2: keeping p fixed, find the prior strength m of a Beta(m p, m(1-p))
    by maximum likelihood (1-D search). m acts like "m crashes' worth" of
    prior information in Phase 5: p_post = (m p + k) / (m + n).
    Large m = little extra variation between sites (binomial is enough).
    """
    glm = sm.GLM(np.column_stack([k, n - k]), X, family=sm.families.Binomial()).fit()
    p = np.clip(np.asarray(glm.predict(X)), 1e-6, 1 - 1e-6)
    ll_binom = float(np.sum(k * np.log(p) + (n - k) * np.log1p(-p)))

    def neg_ll(log_m):
        m = np.exp(log_m)
        return -np.sum(betaln(k + m * p, n - k + m * (1 - p)) - betaln(m * p, m * (1 - p)))

    lo, hi = np.log(0.01), np.log(1e6)
    opt = optimize.minimize_scalar(neg_ll, bounds=(lo, hi), method="bounded")
    m = float(np.exp(opt.x))
    ll_bb = float(-opt.fun)
    # both log-likelihoods leave out the same log C(n, k) term, so they compare
    lr, p_value = lr_test_alpha(ll_binom, ll_bb)
    return {"glm": glm, "p": p, "m": m, "m_at_bound": bool(opt.x > hi - 0.01),
            "ll_binomial": ll_binom, "ll_betabinomial": ll_bb, "lr": lr, "p_value": p_value}
