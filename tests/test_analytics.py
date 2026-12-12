"""Unit tests for the analysis helpers (no database needed)."""
import numpy as np
import pandas as pd

from src.analytics.delivery_drivers import band_table, chi_square


def orders():
    return pd.DataFrame({
        "order_id": list("abcdefgh"),
        "band": ["near"] * 4 + ["far"] * 4,
        "is_late": [False, False, False, True, True, True, False, True],
        "delivery_days": [3, 4, 5, 12, 15, 14, 8, 20],
    })


def test_band_table_rates_and_shares():
    t = band_table(orders(), "band").set_index("band")
    assert t.loc["near", "late_rate"] == 0.25 and t.loc["far", "late_rate"] == 0.75
    assert abs(t.share_of_all_late.sum() - 1) < 1e-9
    assert t.loc["far", "share_of_all_late"] == 0.75


def test_chi_square_detects_a_clear_difference():
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"band": ["a"] * 2000 + ["b"] * 2000,
                       "is_late": np.r_[rng.random(2000) < 0.05, rng.random(2000) < 0.20]})
    r = chi_square(df, "band")
    assert r["p_value"] < 0.001 and 0.1 < r["cramers_v"] < 0.4


def test_chi_square_finds_nothing_when_rates_match():
    rng = np.random.default_rng(1)
    df = pd.DataFrame({"band": ["a"] * 3000 + ["b"] * 3000, "is_late": rng.random(6000) < 0.1})
    assert chi_square(df, "band")["cramers_v"] < 0.03
