"""Empirical Bayes formula, checked by hand and by simulation."""
import numpy as np
import pytest

from src.eb import eb_mean, eb_variance, eb_weight


def test_hand_example():
    # mu = 4, alpha = 0.5 -> w = 1 / (1 + 2) = 1/3; K = 10
    # EB = 1/3 * 4 + 2/3 * 10 = 8
    assert eb_weight(4, 0.5) == pytest.approx(1 / 3)
    assert eb_mean(10, 4, 0.5) == pytest.approx(8.0)
    assert eb_variance(10, 4, 0.5) == pytest.approx(2 / 3 * 8.0)


def test_limits():
    # Poisson (no variation between sites): trust the model completely
    assert eb_mean(10, 4, 0) == pytest.approx(4)
    # huge alpha: trust the count almost completely
    assert eb_mean(10, 4, 1e9) == pytest.approx(10, rel=1e-6)


def test_mixed_alpha_including_zero():
    # one Poisson site type (alpha 0) next to an overdispersed one
    out = eb_mean([10, 10], [4.0, 4.0], [0.0, 0.5])
    assert out.tolist() == pytest.approx([4.0, 8.0])
    assert np.isfinite(eb_variance([10, 10], [4.0, 4.0], [0.0, 0.5])).all()


def test_eb_is_the_posterior_mean_by_simulation():
    rng = np.random.default_rng(0)
    mu, alpha = 3.0, 0.8
    lam = rng.gamma(1 / alpha, alpha * mu, 2_000_000)
    k = rng.poisson(lam)
    for value in (0, 2, 8):
        assert lam[k == value].mean() == pytest.approx(eb_mean(value, mu, alpha), rel=0.02)
