"""Interval strategies. Residuals are scaled by the meter's 28-day mean s:
r = (y - point) / s, interval = [point + s * q_lo, point + s * q_hi].

S0 source split conformal  per-horizon quantiles of source-site residuals
S1 source CQR               LightGBM 10% / 90% quantile models, conformalised
                            per horizon on the source calibration window
S2 target conformal         per-site, per-horizon quantiles of the site's own
                            residuals from the early-data budget
S3 rescaled source          S0 quantiles times one factor per site, the
                            smallest that covers the site's budget residuals
"""
import math

import numpy as np

from . import config as C


def conformal_bounds(r, alpha=C.ALPHA):
    """Equal-tailed split-conformal quantiles with the finite-sample
    correction: lower = k_lo-th smallest with k_lo = floor((n+1) alpha/2),
    upper = k_hi-th smallest with k_hi = ceil((n+1)(1 - alpha/2)).
    Out-of-range ranks give infinite bounds."""
    r = np.sort(np.asarray(r, float))
    n = len(r)
    if n == 0:
        return -math.inf, math.inf
    k_lo = math.floor((n + 1) * alpha / 2)
    k_hi = math.ceil((n + 1) * (1 - alpha / 2))
    lo = r[k_lo - 1] if k_lo >= 1 else -math.inf
    hi = r[k_hi - 1] if k_hi <= n else math.inf
    return float(lo), float(hi)


def conformal_upper(scores, alpha=C.ALPHA):
    """One-sided quantile for CQR scores: ceil((n+1)(1-alpha))-th smallest."""
    s = np.sort(np.asarray(scores, float))
    k = math.ceil((len(s) + 1) * (1 - alpha))
    return float(s[k - 1]) if k <= len(s) else math.inf


def residuals(df):
    return (df.actual - df.point) / df.scale


def fit_s0(cal):
    """cal: source rows in the calibration window -> {h: (q_lo, q_hi)}."""
    r = residuals(cal)
    return {h: conformal_bounds(r[cal.h == h]) for h in range(24)}


def fit_s1(cal):
    y = cal.actual / cal.scale
    score = np.maximum(cal.q10 - y, y - cal.q90)
    return {h: conformal_upper(score[cal.h == h]) for h in range(24)}


def fit_s2(budget):
    """budget: target rows from the early-data window -> {(site, h): (q_lo, q_hi)}."""
    r = residuals(budget)
    return {(s, h): conformal_bounds(r[(budget.site_id == s) & (budget.h == h)])
            for s in budget.site_id.unique() for h in range(24)}


def fit_s3(budget, s0):
    """One factor per site: the smallest lambda on the grid such that the
    S0 interval scaled by lambda covers at least ceil((n+1)(1-alpha)) of the
    site's n budget residuals (the conformal rank, so the factor is a
    finite-sample conformal quantile of the site's scores)."""
    out = {}
    r = residuals(budget)
    lo = budget.h.map(lambda h: s0[h][0]).to_numpy()
    hi = budget.h.map(lambda h: s0[h][1]).to_numpy()
    for s in budget.site_id.unique():
        m = (budget.site_id == s).to_numpy()
        rs, l_, h_ = r.to_numpy()[m], lo[m], hi[m]
        need = math.ceil((m.sum() + 1) * (1 - C.ALPHA))
        lam = math.inf
        for g in C.LAMBDA_GRID:
            if ((rs >= g * l_) & (rs <= g * h_)).sum() >= need:
                lam = g
                break
        out[s] = lam
    return out


def apply(df, strategy, params, s0=None):
    """Add lo / hi (kWh) for one strategy."""
    p, s = df.point.to_numpy(), df.scale.to_numpy()
    if strategy == "S0":
        ql = df.h.map(lambda h: params[h][0]).to_numpy()
        qh = df.h.map(lambda h: params[h][1]).to_numpy()
        lo, hi = p + s * ql, p + s * qh
    elif strategy == "S1":
        Q = df.h.map(params).to_numpy()
        lo, hi = (df.q10.to_numpy() - Q) * s, (df.q90.to_numpy() + Q) * s
    elif strategy == "S2":
        key = list(zip(df.site_id, df.h))
        ql = np.array([params.get(k, (-math.inf, math.inf))[0] for k in key])
        qh = np.array([params.get(k, (-math.inf, math.inf))[1] for k in key])
        lo, hi = p + s * ql, p + s * qh
    elif strategy == "S3":
        lam = df.site_id.map(params).to_numpy()
        ql = df.h.map(lambda h: s0[h][0]).to_numpy()
        qh = df.h.map(lambda h: s0[h][1]).to_numpy()
        lo, hi = p + s * lam * ql, p + s * lam * qh
    else:
        raise ValueError(strategy)
    return np.clip(lo, 0, None), hi
