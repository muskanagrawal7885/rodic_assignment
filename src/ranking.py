"""Phase 5: Empirical Bayes ranking with extra weight on major crashes.

For each site (before period only):

  EB_total  = EB of the total count       (Gamma prior: mu, alpha from Phase 4)
  p_post    = (m * p_prior + k_major) / (m + k_total)   (Beta prior, Phase 4)
  EB_major  = EB_total * p_post
  EB_minor  = EB_total * (1 - p_post)

The likelihood is Poisson(total) x Binomial(major | total) and the priors
are independent, so the posterior splits and EB_major is exactly
E[lambda * p | data]. Expected values for a site "like this one":

  M_major = mu * p_prior,   M_minor = mu * (1 - p_prior)

Ranking score (potential for safety improvement):

  score = (EB_minor - M_minor) + W * (EB_major - M_major)

With W = 1 this is just EB_total - mu.
"""
import numpy as np
import pandas as pd
from scipy import stats

from src.eb import eb_mean, eb_variance, eb_weight


def refuse_sample_mode(cfg):
    """Thinned data changes alpha and therefore every EB weight."""
    if cfg["loading"].get("sample_frac"):
        raise RuntimeError("loading.sample_frac is set: rankings are only made on the full data. "
                           "Set it to null in config.yaml and rerun phases 2-4.")


def prob_above_expected(k, mu, alpha):
    """P(true mean > mu | K = k): posterior is Gamma(1/alpha + k, rate 1/(alpha mu) + 1).

    A second view of 'is this site worse than expected', which also uses
    how uncertain the estimate is, not only its size.
    """
    shape = 1.0 / alpha + np.asarray(k, dtype=float)
    rate = 1.0 / (alpha * np.asarray(mu, dtype=float)) + 1.0
    return stats.gamma.sf(mu, shape, scale=1.0 / rate)


def eb_scores(s, weight, alpha_col="alpha"):
    """EB estimates and the ranking score for every site.

    s: Phase 4 site table with n_before, n_major, mu_before, p_major_prior,
       m_major and an alpha column.
    """
    k, kmaj = s["n_before"].to_numpy(float), s["n_major"].to_numpy(float)
    mu, alpha = s["mu_before"].to_numpy(), s[alpha_col].to_numpy()
    p0, m = s["p_major_prior"].to_numpy(), s["m_major"].to_numpy()

    out = pd.DataFrame(index=s.index)
    out["w"] = eb_weight(mu, alpha)
    out["eb_total"] = eb_mean(k, mu, alpha)
    out["eb_sd"] = np.sqrt(eb_variance(k, mu, alpha))
    out["p_major_post"] = (m * p0 + kmaj) / (m + k)
    out["eb_major"] = out["eb_total"] * out["p_major_post"]
    out["eb_minor"] = out["eb_total"] - out["eb_major"]
    out["excess_major"] = out["eb_major"] - mu * p0
    out["excess_minor"] = out["eb_minor"] - mu * (1 - p0)
    out["score"] = out["excess_minor"] + weight * out["excess_major"]
    out["prob_above_expected"] = prob_above_expected(k, mu, alpha)
    return out


def rank_by(df, col, tie_breaker="n_before"):
    """1 = worst. Ties broken by the raw count, then by site id, so the
    order is the same on every run."""
    order = df.reset_index().sort_values([col, tie_breaker, df.index.name or "index"],
                                         ascending=[False, False, True])
    return pd.Series(np.arange(1, len(df) + 1), index=order[df.index.name or "index"].to_numpy())


def top_n(df, col, n):
    return rank_by(df, col).nsmallest(n).index


def overlap(a, b):
    return len(set(a) & set(b))
