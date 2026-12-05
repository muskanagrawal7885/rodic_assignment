"""EB ranking score, checked on small hand-made sites."""
import numpy as np
import pandas as pd
import pytest

from src import ranking as R
from src.eb import eb_mean


def sites(**cols):
    base = {"n_before": [10], "n_major": [4], "mu_before": [4.0], "alpha": [0.5],
            "p_major_prior": [0.2], "m_major": [5.0]}
    base.update({k: [v] if np.isscalar(v) else v for k, v in cols.items()})
    n = max(len(v) for v in base.values())
    df = pd.DataFrame({k: v * n if len(v) == 1 else v for k, v in base.items()})
    df.index = [f"S{i}" for i in range(len(df))]
    df.index.name = "site_id"
    return df


def test_hand_example():
    # EB_total = 8 (see test_eb). p_post = (5*0.2 + 4) / (5 + 10) = 1/3
    s = R.eb_scores(sites(), weight=3)
    row = s.iloc[0]
    assert row["eb_total"] == pytest.approx(8.0)
    assert row["p_major_post"] == pytest.approx(1 / 3)
    assert row["eb_major"] == pytest.approx(8 / 3)
    # expected: major 4*0.2 = 0.8, minor 3.2
    assert row["excess_major"] == pytest.approx(8 / 3 - 0.8)
    assert row["excess_minor"] == pytest.approx(16 / 3 - 3.2)
    assert row["score"] == pytest.approx((16 / 3 - 3.2) + 3 * (8 / 3 - 0.8))


def test_weight_one_is_plain_eb_excess():
    s = sites(n_before=[3, 50, 7], n_major=[0, 20, 7], mu_before=[2.0, 30.0, 9.0],
              alpha=[0.5, 0.5, 0.5], p_major_prior=[0.1, 0.3, 0.5], m_major=[2.0, 2.0, 2.0])
    out = R.eb_scores(s, weight=1)
    expected = eb_mean(s["n_before"], s["mu_before"], 0.5) - s["mu_before"]
    assert np.allclose(out["score"], expected)


def test_more_major_crashes_rank_higher_at_equal_counts():
    s = sites(n_before=[20, 20], n_major=[2, 15], mu_before=[5.0, 5.0], alpha=[0.5, 0.5],
              p_major_prior=[0.2, 0.2], m_major=[5.0, 5.0])
    out = R.eb_scores(s, weight=3)
    assert out["score"].iloc[1] > out["score"].iloc[0]


def test_less_information_means_more_shrinkage():
    # same site type (alpha) and same raw excess K - mu = 6.
    # A: mu 2, K 8   -> w = 1/3,  EB = 6.00, excess 4.00
    # B: mu 20, K 26 -> w = 1/21, EB = 25.71, excess 5.71
    s = sites(n_before=[8, 26], n_major=[0, 0], mu_before=[2.0, 20.0], alpha=[1.0, 1.0])
    out = R.eb_scores(s, weight=1)
    assert out["score"].tolist() == pytest.approx([4.0, 5.714], abs=1e-3)


def test_prob_above_expected():
    assert R.prob_above_expected(30, 5.0, 0.5) > 0.95
    assert R.prob_above_expected(0, 5.0, 0.5) < 0.2
    assert R.prob_above_expected(30, 5.0, 0.5) > R.prob_above_expected(6, 5.0, 0.5)


def test_rank_ties_are_deterministic():
    df = sites(n_before=[5, 9, 5], n_major=[0, 0, 0])
    df["v"] = [1.0, 1.0, 2.0]
    r = R.rank_by(df, "v")
    # S2 has the best value; S0 and S1 tie, the higher raw count wins
    assert r.sort_values().index.tolist() == ["S2", "S1", "S0"]


def test_refuses_sample_mode():
    with pytest.raises(RuntimeError, match="sample_frac"):
        R.refuse_sample_mode({"loading": {"sample_frac": 0.05}})
    R.refuse_sample_mode({"loading": {"sample_frac": None}})
