"""Coverage, gap, width, point error, and the week-block bootstrap."""
import numpy as np
import pandas as pd

from . import config as C


def summary(y, lo, hi, point):
    y, lo, hi, point = (np.asarray(a, float) for a in (y, lo, hi, point))
    cov = float(((y >= lo) & (y <= hi)).mean())
    finite = np.isfinite(hi - lo)
    return {
        "n": int(len(y)),
        "coverage": cov,
        "gap_pp": 100 * (cov - C.NOMINAL),
        "mean_width_kwh": float((hi - lo)[finite].mean()) if finite.any() else np.inf,
        "rel_width": float((hi - lo)[finite].sum() / y[finite].sum()) if finite.any() else np.inf,
        "infinite_share": float(1 - finite.mean()),
        "mae_kwh": float(np.abs(point - y).mean()),
        "nmae": float(np.abs(point - y).sum() / y.sum()),
    }


def gap_pp(hits, nominal=C.NOMINAL):
    """Signed gap in percentage points: 7 hits in 10 at 80% -> -10."""
    hits = np.asarray(hits, bool)
    return 100 * (hits.mean() - nominal)


def week_of(issue_day):
    """Block id: calendar week of the issue date (Monday start)."""
    d = pd.Timestamp(C.START) + pd.to_timedelta(np.asarray(issue_day), "D")
    return ((d - pd.Timestamp("2016-01-04")) // pd.Timedelta("7D")).to_numpy()


def block_bootstrap(blocks, stat, n_boot=C.N_BOOT, seed=C.SEED):
    """Resample whole blocks with replacement. stat(block_weights) -> float,
    where block_weights maps each unique block to its multiplicity. The same
    draw is applied to every group, so source / target / strategy contrasts
    stay paired by week."""
    rng = np.random.default_rng(seed)
    ub = np.unique(blocks)
    vals = []
    for _ in range(n_boot):
        pick = rng.choice(ub, len(ub), replace=True)
        w = pd.Series(pick).value_counts()
        vals.append(stat(w.reindex(ub, fill_value=0)))
    vals = np.array(vals)
    return {"lo": float(np.quantile(vals, 0.025)), "hi": float(np.quantile(vals, 0.975)),
            "sd": float(vals.std(ddof=1)), "n_blocks": int(len(ub))}


def weighted_mean(values, blocks, w):
    """Mean of values with each row weighted by its block's multiplicity."""
    rw = pd.Series(blocks).map(w).to_numpy()
    return float((np.asarray(values, float) * rw).sum() / rw.sum())
