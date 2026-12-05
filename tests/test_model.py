"""Phase 4 models on simulated sites where the true answer is known."""
import numpy as np
import pandas as pd
import pytest

from src import model as M

YEARS = 3.78


def simulate(n=6000, alpha=1.0, seed=0):
    """Sites with one 0/1 attribute; keep only those with >= 1 crash."""
    rng = np.random.default_rng(seed)
    signal = rng.random(n) < 0.4
    mu = np.exp(-0.5 + 0.7 * signal + np.log(YEARS))
    lam = rng.gamma(1 / alpha, alpha * mu) if alpha > 0 else mu
    y = rng.poisson(lam)
    t = pd.DataFrame({"n_before": y, "share_traffic_signal": signal.astype(float)})
    return t[t["n_before"] > 0].reset_index(drop=True)


def fit(t, family, truncated=True):
    X = M.design_matrix(t, ["Traffic_Signal"])
    off = np.full(len(t), np.log(YEARS))
    return M.fit_counts(t["n_before"].to_numpy(), X, off, family, truncated), X


def test_truncated_nb_recovers_true_values():
    t = simulate(alpha=1.0)
    res, X = fit(t, "negative_binomial")
    b = M.coefs(res, X)
    assert b["const"] == pytest.approx(-0.5, abs=0.15)
    assert b["share_traffic_signal"] == pytest.approx(0.7, abs=0.15)
    assert M.alpha_of(res, X) == pytest.approx(1.0, abs=0.25)


def test_ignoring_truncation_biases_the_mean_up():
    # an ordinary NB fitted to zero-truncated data has no zeros to pull it down
    t = simulate(alpha=1.0)
    trunc, X = fit(t, "negative_binomial", truncated=True)
    plain, _ = fit(t, "negative_binomial", truncated=False)
    assert M.coefs(plain, X)["const"] > M.coefs(trunc, X)["const"] + 0.2


def test_lr_test_detects_overdispersion_and_not_when_absent():
    over = simulate(alpha=1.0)
    ll = {f: fit(over, f)[0].llf for f in M.MODELS}
    _, p = M.lr_test_alpha(ll["poisson"], ll["negative_binomial"])
    assert p < 1e-6

    pois = simulate(alpha=0, seed=1)
    ll = {f: fit(pois, f)[0].llf for f in M.MODELS}
    _, p = M.lr_test_alpha(ll["poisson"], ll["negative_binomial"])
    assert p > 0.01


def test_truncated_probabilities_sum_to_number_of_sites():
    mu = np.array([0.3, 2.0, 15.0])
    for alpha in (0, 0.8):
        assert M.expected_frequencies(mu, alpha).sum() == pytest.approx(3.0)


def test_truncated_mean_and_variance_match_simulation():
    rng = np.random.default_rng(3)
    mu, alpha = 1.5, 0.6
    k = rng.poisson(rng.gamma(1 / alpha, alpha * mu, 400_000))
    k = k[k > 0]
    mean, var = M.truncated_mean_var(np.array([mu]), alpha)
    assert mean[0] == pytest.approx(k.mean(), rel=0.01)
    assert var[0] == pytest.approx(k.var(), rel=0.03)


def test_design_matrix_baseline_rare_levels_and_constant_columns():
    t = pd.DataFrame({
        "site_type": ["a"] * 50 + ["b"] * 40 + ["c"] * 5,
        "share_railway": 0.0,                       # never varies -> dropped
        "share_stop": np.linspace(0, 1, 95),
    })
    X = M.design_matrix(t, ["site_type", "Railway", "Stop"], min_level_sites=30)
    # "a" is the most common level -> baseline; "c" is too rare -> folded in
    assert list(X.columns) == ["const", "site_type_b", "share_stop"]


def test_road_class():
    roads = pd.Series(["I-80 & SAN FRANCISCO-OAKLAND BAY BRG", "US-101", "CA-60 & POMONA FWY",
                       "SAN DIEGO FWY", "MAIN ST & 1ST ST", "S AZUSA AVE", "VALLEY BLVD",
                       "OAK CT", "AVENUE RD", None])
    assert M.road_class(roads).tolist() == [
        "interstate", "numbered_route", "numbered_route", "named_freeway", "street",
        "major_street", "major_street", "local_street", "street", "street"]


def test_prepare_refuses_sites_without_crashes():
    t = pd.DataFrame({"n_before": [0, 3], "n_source2": [0, 1], "roads": ["A ST", "B ST"]})
    with pytest.raises(ValueError):
        M.prepare(t)


def test_split_check_prefers_eb_when_sites_regress_to_the_mean():
    # true site rates vary (NB); period 1 predicts period 2 for the same sites
    rng = np.random.default_rng(6)
    n = 8000
    signal = rng.random(n) < 0.4
    mu_year = np.exp(0.2 + 0.7 * signal)
    lam = rng.gamma(1 / 0.7, 0.7 * mu_year)
    k1, k2 = rng.poisson(lam * 2.0), rng.poisson(lam * 2.0)
    t = pd.DataFrame({"share_traffic_signal": signal.astype(float)})
    X = M.design_matrix(t, ["Traffic_Signal"])
    _, _, _, res = M.split_validation(k1, k2, X, 2.0, 2.0)
    dev = res.set_index("method")["mean_poisson_deviance"]
    assert dev["eb_ordinary_nb"] < dev["raw_count"]
    assert dev["eb_truncated_nb"] < dev["raw_count"]
    assert dev["eb_ordinary_nb"] < dev["poisson_mean_only"]
    # calibrating alpha can only match or beat the ML alpha (it is in the grid)
    assert dev["eb_calibrated_alpha"] <= dev["eb_ordinary_nb"] + 1e-12
    # sites with 0 first-part crashes are dropped (like the real data), yet the
    # alpha that best predicts the second part lands near the true 0.7
    alpha = res.set_index("method")["alpha"]
    assert alpha["eb_calibrated_alpha"] == pytest.approx(0.7, rel=0.35)


def test_degenerate_truncated_fit_is_flagged():
    # log-series-like counts (far more 1s than any NB allows): alpha runs away
    rng = np.random.default_rng(7)
    y = rng.logseries(0.9, 5000)
    t = pd.DataFrame({"n_before": y, "share_traffic_signal": rng.random(5000)})
    res, X = fit(t, "negative_binomial")
    assert res is None or M.alpha_of(res, X) > M.DEGENERATE_ALPHA


def test_beta_binomial_recovers_prior_strength():
    rng = np.random.default_rng(4)
    n = rng.integers(1, 60, 8000)
    p_true, m_true = 0.3, 8.0
    p_site = rng.beta(m_true * p_true, m_true * (1 - p_true), len(n))
    k = rng.binomial(n, p_site)
    X = pd.DataFrame({"const": np.ones(len(n))})
    r = M.fit_major_share(k, n, X)
    assert r["p"].mean() == pytest.approx(p_true, abs=0.02)
    assert r["m"] == pytest.approx(m_true, rel=0.2)
    assert r["p_value"] < 1e-6


def test_beta_binomial_says_binomial_is_enough_when_it_is():
    rng = np.random.default_rng(5)
    n = rng.integers(1, 60, 8000)
    k = rng.binomial(n, 0.3)
    r = M.fit_major_share(k, n, pd.DataFrame({"const": np.ones(len(n))}))
    assert r["m"] > 200 or r["p_value"] > 0.01
