"""Point model (same features / parameters as energy ops forecast project, retrained on 2016
only) and the 10% / 90% quantile models used by CQR."""
import lightgbm as lgb
import numpy as np
import pandas as pd

from . import config as C
from .features import FEATURES, build

BASE = {"learning_rate": 0.05, "num_leaves": 63, "min_data_in_leaf": 200, "feature_fraction": 0.9,
        "bagging_fraction": 0.8, "bagging_freq": 1, "seed": C.SEED, "num_threads": 2, "verbose": -1,
        "deterministic": True, "force_row_wise": True}
OBJECTIVES = {"point": {"objective": "l1"},
              "q10": {"objective": "quantile", "alpha": 0.1},
              "q90": {"objective": "quantile", "alpha": 0.9}}


def eligible(f):
    with np.errstate(invalid="ignore"):
        return (f["scale"] > 0) & (f["cov7"] >= C.MIN_RECENT_COVERAGE)


def table(f, days, meters):
    """Long table of model-eligible (issue, meter, hour) rows."""
    ok = eligible(f)
    n, M = ok.shape
    ii, mm = np.nonzero(ok)
    X = f["X"][ii, mm].reshape(-1, len(FEATURES))
    rows = pd.DataFrame({
        "issue_day": np.repeat(np.asarray(days)[ii], 24),
        "meter_id": np.repeat(meters.meter_id.to_numpy()[mm], 24),
        "site_id": np.repeat(meters.site_id.to_numpy()[mm], 24),
        "h": np.tile(np.arange(24), len(ii)),
        "scale": np.repeat(f["scale"][ii, mm], 24),
        "actual": f["target"][ii, mm].reshape(-1),
    })
    rows["target_hour"] = (rows.issue_day + 1) * 24 + rows.h
    return rows, X


def train_all(f_fit, f_es, days_fit, days_es, meters):
    fit, Xf = table(f_fit, days_fit, meters)
    es, Xe = table(f_es, days_es, meters)
    kf, ke = fit.actual.notna().to_numpy(), es.actual.notna().to_numpy()
    yf, ye = (fit.actual / fit.scale).to_numpy()[kf], (es.actual / es.scale).to_numpy()[ke]
    boosters, info = {}, {}
    for name, obj in OBJECTIVES.items():
        b = lgb.train({**BASE, **obj}, lgb.Dataset(Xf[kf], yf, feature_name=FEATURES), num_boost_round=3000,
                      valid_sets=[lgb.Dataset(Xe[ke], ye, feature_name=FEATURES)],
                      callbacks=[lgb.early_stopping(100, verbose=False)])
        boosters[name] = b
        info[name] = {"best_iteration": b.best_iteration, "rows_fit": int(kf.sum()), "rows_early_stop": int(ke.sum())}
    return boosters, info


def predict(boosters, f, days, meters):
    rows, X = table(f, days, meters)
    for name, b in boosters.items():
        p = b.predict(X, num_iteration=b.best_iteration or None, num_threads=BASE["num_threads"])
        rows[name] = np.clip(p, 0, None) * rows.scale if name == "point" else p
    return rows


def predict_group(boosters, Y, T, ms, meters, period_names):
    from .data import period_days
    out = []
    for pn in period_names:
        days = period_days(pn)
        f = build(Y, T, ms, days)
        r = predict(boosters, f, days, meters)
        r["period"] = pn
        out.append(r)
    return pd.concat(out, ignore_index=True)
