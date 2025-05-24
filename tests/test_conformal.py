import math

import numpy as np
import pandas as pd
import pytest

from shiftcal import config as C
from shiftcal.conformal import apply, capped, conformal_bounds, conformal_upper, fit_s0, fit_s3
from shiftcal.metrics import gap_pp, summary, week_of


def test_seven_hits_in_ten_is_minus_ten_points():
    assert gap_pp([True] * 7 + [False] * 3) == pytest.approx(-10.0)


def test_conformal_ranks_with_finite_sample_correction():
    r = np.arange(1, 100)            # n = 99: (n+1)*0.1 = 10 -> 10th smallest, (n+1)*0.9 = 90 -> 90th
    lo, hi = conformal_bounds(r, alpha=0.2)
    assert (lo, hi) == (10, 90)


def test_conformal_small_n_gives_infinite_bounds():
    lo, hi = conformal_bounds([0.1, 0.2, 0.3], alpha=0.2)   # k_lo = floor(0.4) = 0, k_hi = ceil(3.6) = 4 > 3
    assert lo == -math.inf and hi == math.inf


def test_conformal_upper():
    assert conformal_upper(np.arange(1, 10), alpha=0.2) == 8          # ceil(10 * 0.8) = 8
    assert conformal_upper([1.0], alpha=0.2) == math.inf


def test_exchangeable_coverage_is_close_to_nominal():
    rng = np.random.default_rng(1)
    cover = []
    for _ in range(300):
        r = rng.standard_normal(200)
        lo, hi = conformal_bounds(r[:100])
        cover.append(((r[100:] >= lo) & (r[100:] <= hi)).mean())
    assert abs(np.mean(cover) - C.NOMINAL) < 0.02
    assert np.mean(cover) >= C.NOMINAL - 0.005


def frame(n=48, scale=10.0, err=1.0):
    return pd.DataFrame({"h": np.tile(np.arange(24), n // 24), "site_id": "X", "scale": scale,
                         "point": 100.0, "actual": 100.0 + err * np.linspace(-1, 1, n)})


def test_norm_floor_for_tiny_meters():
    df = frame(scale=0.01)
    s0 = {h: (-1.0, 1.0) for h in range(24)}
    lo, hi = apply(df, "S0", s0)
    assert np.allclose(hi - lo, 2 * C.NORM_FLOOR_KWH)       # floor, not 0.02


def test_s3_factor_and_cap():
    s0 = {h: (-0.05, 0.05) for h in range(24)}
    df = frame(scale=10.0, err=1.0)                       # residuals up to +-0.1 in scaled units
    lam = fit_s3(df, s0)
    assert 1.5 <= lam["X"] <= 2.0
    huge = frame(scale=10.0, err=1000.0)
    assert fit_s3(huge, s0)["X"] == C.LAMBDA_GRID[-1]
    assert capped(fit_s3(huge, s0)) == ["X"]


def test_fit_s0_per_horizon():
    df = frame(n=24 * 50)
    q = fit_s0(df)
    assert set(q) == set(range(24))


def test_summary_width_and_gap():
    s = summary([1, 2, 3, 4], [0, 0, 0, 5], [2, 2, 2, 6], [1, 2, 3, 4])
    assert s["coverage"] == 0.5 and s["gap_pp"] == pytest.approx(-30)
    assert s["mean_width_kwh"] == pytest.approx(1.75)


def test_week_blocks_start_on_monday():
    # 2017-04-17 is a Monday: days 2017-04-16 (Sun) and 2017-04-17 differ, 17..23 share a block
    d = lambda s: (pd.Timestamp(s) - pd.Timestamp(C.START)).days
    w = week_of([d("2017-04-16"), d("2017-04-17"), d("2017-04-23")])
    assert w[0] != w[1] and w[1] == w[2]
