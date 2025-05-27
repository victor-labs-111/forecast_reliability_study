"""Sensitivity analyses listed in the protocol (run after study.py).

    python sensitivity.py --group explore|final

  budget        S2 / S3 with 7, 14 or 28 days of early target data
                (always the days just before the evaluation start)
  source window S0 calibrated on the last 30 vs all 90 days of 2017 Q1
  month         S0 coverage by evaluation month, source vs target
  leave-one-out primary change with each target site left out
  buildings     primary change with a building-level (meter) bootstrap
  completeness  S0 target coverage for meters with >= / < 90% of their
                evaluation issues usable
Writes results/<group>/sensitivity.json and sensitivity_budget.csv.
"""
import argparse
import json

import numpy as np
import pandas as pd

from shiftcal import config as C
from shiftcal.conformal import apply, fit_s0, fit_s2, fit_s3
from shiftcal.data import day_index, meters_for
from shiftcal.models import predict_group
from study import boosters, predictions

EXTRA = ("2017-03-18", "2017-03-31")       # target days 15-28 before the evaluation start


def hits(df, s, fits):
    lo, hi = apply(df, s, fits[s], s0=fits.get("S0"))
    return (df.actual >= lo) & (df.actual <= hi), np.nansum(np.where(np.isfinite(hi - lo), hi - lo, np.nan)) / df.actual.sum()


def extra_target_rows(group, b):
    path = C.CACHE / f"pred_{group}_extra.parquet"
    if path.exists():
        return pd.read_parquet(path)
    a = np.load(C.CACHE / f"arrays_{group}.npz")
    C.PERIODS["_extra"] = EXTRA
    p = predict_group(b, a["Y"], a["T"], a["meter_site"], meters_for(group), ("_extra",))
    del C.PERIODS["_extra"]
    p = p[p.actual.notna()].reset_index(drop=True)
    p.to_parquet(path, index=False)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", required=True, choices=["explore", "final"])
    args = ap.parse_args()
    out = C.RESULTS / args.group
    b = boosters()
    src, _ = predictions("source", b)
    tgt, _ = predictions(args.group, b)
    pre = pd.concat([tgt[tgt.period == "target_budget"], extra_target_rows(args.group, b)], ignore_index=True)
    cal = src[src.period == "source_cal"]
    ev_s, ev_t = src[src.period == "eval"].copy(), tgt[tgt.period == "eval"].copy()
    s0 = fit_s0(cal)
    base_src, _ = hits(ev_s, "S0", {"S0": s0})
    base_tgt, base_w = hits(ev_t, "S0", {"S0": s0})
    res = {"group": args.group}

    # budget
    eval_start = day_index(C.PERIODS["eval"][0])
    rows = []
    for B in (7, 14, 28):
        bud = pre[pre.issue_day >= eval_start - B]
        fits = {"S0": s0, "S2": fit_s2(bud)}
        fits["S3"] = fit_s3(bud, s0)
        for s in ("S2", "S3"):
            h, w = hits(ev_t, s, fits)
            rows.append({"budget_days": B, "strategy": s, "coverage": h.mean(), "gap_pp": 100 * (h.mean() - C.NOMINAL),
                         "rel_width": w, "minus_S0_pp": 100 * (h.mean() - base_tgt.mean()),
                         "capped_sites": ",".join(k for k, v in fits["S3"].items() if v >= C.LAMBDA_GRID[-1]) if s == "S3" else ""})
    pd.DataFrame(rows).to_csv(out / "sensitivity_budget.csv", index=False, float_format="%.4f")
    res["budget"] = rows

    # source window
    last30 = cal[cal.issue_day > day_index(C.PERIODS["source_cal"][1]) - 30]
    s0_30 = fit_s0(last30)
    hs, _ = hits(ev_s, "S0", {"S0": s0_30})
    ht, w30 = hits(ev_t, "S0", {"S0": s0_30})
    res["source_window"] = {"90_days": {"source_cov": base_src.mean(), "target_cov": base_tgt.mean(), "target_rel_width": base_w,
                                        "change_pp": 100 * (base_tgt.mean() - base_src.mean())},
                            "30_days": {"source_cov": hs.mean(), "target_cov": ht.mean(), "target_rel_width": w30,
                                        "change_pp": 100 * (ht.mean() - hs.mean())}}

    # month
    month = lambda df: (pd.Timestamp(C.START) + pd.to_timedelta(df.issue_day + 1, "D")).dt.month
    ms, mt = base_src.groupby(month(ev_s).values).mean(), base_tgt.groupby(month(ev_t).values).mean()
    res["by_month"] = [{"month": int(m), "source_cov": float(ms[m]), "target_cov": float(mt[m]),
                        "change_pp": float(100 * (mt[m] - ms[m]))} for m in ms.index if m in mt.index]

    # leave one target site out
    res["leave_one_site_out"] = {site: float(100 * (base_tgt[ev_t.site_id != site].mean() - base_src.mean()))
                                 for site in sorted(ev_t.site_id.unique())}

    # building-level bootstrap (meters resampled within source and within target)
    rng = np.random.default_rng(C.SEED)
    gs = pd.DataFrame({"m": ev_s.meter_id.values, "h": base_src.values}).groupby("m").h.agg(["sum", "size"])
    gt = pd.DataFrame({"m": ev_t.meter_id.values, "h": base_tgt.values}).groupby("m").h.agg(["sum", "size"])
    draws = []
    for _ in range(C.N_BOOT):
        a = gs.iloc[rng.integers(0, len(gs), len(gs))].sum()
        c = gt.iloc[rng.integers(0, len(gt), len(gt))].sum()
        draws.append(100 * (c["sum"] / c["size"] - a["sum"] / a["size"]))
    res["building_bootstrap_change_pp"] = {"lo": float(np.quantile(draws, 0.025)), "hi": float(np.quantile(draws, 0.975)),
                                           "n_source_meters": len(gs), "n_target_meters": len(gt)}

    # completeness of the target meters
    n_issues = ev_t.groupby("meter_id").issue_day.nunique()
    full = n_issues / (day_index(C.PERIODS["eval"][1]) - eval_start + 1) >= 0.9
    strat = ev_t.meter_id.map(full)
    res["completeness"] = {k: {"meters": int((full == v).sum()), "target_cov_S0": float(base_tgt[strat == v].mean())
                               if (strat == v).any() else None}
                           for k, v in (("usable_90pct_plus", True), ("usable_below_90pct", False))}

    with open(out / "sensitivity.json", "w") as f:
        json.dump(res, f, indent=2, default=float)
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
