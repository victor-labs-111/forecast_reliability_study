"""Run the study for one group of target sites.

    python study.py --group explore     # project-11 val/test sites: exploratory
    python study.py --group final       # reserved sites: only after the protocol is frozen

Source = project-11 training sites. All strategies are fitted on the
calibration data named in the protocol and scored on the same evaluation
issue dates and horizons for source and target. Writes results/<group>/.
"""
import argparse
import hashlib
import json

import matplotlib

matplotlib.use("Agg")
import lightgbm as lgb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from shiftcal import config as C
from shiftcal.conformal import apply, capped, fit_s0, fit_s1, fit_s2, fit_s3
from shiftcal.data import (dense, load_final_columns, meters_for, pick_final_meters, protocol_is_frozen,
                           weather)
from shiftcal.metrics import summary, week_of
from shiftcal.models import predict_group

STRATS = ("S0", "S1", "S2", "S3")
TARGET_ONLY = ("S2", "S3")


def boosters():
    return {n: lgb.Booster(model_file=str(C.MODELS / f"{n}.txt")) for n in ("point", "q10", "q90")}


def final_arrays():
    """First (and only) read of the reserved sites."""
    if not protocol_is_frozen():
        raise SystemExit("protocol is not frozen - refusing to read the reserved sites")
    wide = load_final_columns()
    meters = pick_final_meters(wide)
    meters.to_csv(C.MANIFESTS / "meters_final.csv", index=False)
    wx = weather(sorted(meters.site_id.unique()), allow_reserved=True)
    Y, T, ms = dense(wide[["timestamp"] + meters.meter_id.tolist()], meters, wx)
    record = {"protocol_sha256": (C.PROTOCOL / "FROZEN").read_text().split()[0],
              "reserved_columns_read": int(wide.shape[1] - 1), "meters_selected": len(meters),
              "meters_by_site": meters.site_id.value_counts().sort_index().to_dict(),
              "manifest_sha256": hashlib.sha256((C.MANIFESTS / "meters_final.csv").read_bytes()).hexdigest()}
    return Y, T, ms, meters, record


def predictions(group, b):
    path = C.CACHE / f"pred_{group}.parquet"
    if path.exists():
        return pd.read_parquet(path), None
    record = None
    if group == "final":
        Y, T, ms, meters, record = final_arrays()
        np.savez(C.CACHE / "arrays_final.npz", Y=Y, T=T, meter_site=ms)
    else:
        a = np.load(C.CACHE / f"arrays_{group}.npz")
        Y, T, ms, meters = a["Y"], a["T"], a["meter_site"], meters_for(group)
    periods = ("source_cal", "eval") if group == "source" else ("target_budget", "eval")
    p = predict_group(b, Y, T, ms, meters, periods)
    p = p[p.actual.notna()].reset_index(drop=True)
    p.to_parquet(path, index=False)
    return p, record


def add_intervals(ev, fits, target):
    for s in STRATS:
        if s in TARGET_ONLY and not target:
            continue
        lo, hi = apply(ev, s, fits[s], s0=fits["S0"])
        ev[f"lo_{s}"], ev[f"hi_{s}"] = lo, hi
        ev[f"hit_{s}"] = (ev.actual >= lo) & (ev.actual <= hi)
    return ev


def weekly(ev, strats):
    """Per-week sums so the bootstrap only has to reweight weeks."""
    ev = ev.assign(week=week_of(ev.issue_day))
    agg = {"n": ("actual", "size"), "load": ("actual", "sum"), "abs_err": ("abs_err", "sum")}
    for s in strats:
        ev[f"w_{s}"] = np.where(np.isfinite(ev[f"hi_{s}"] - ev[f"lo_{s}"]), ev[f"hi_{s}"] - ev[f"lo_{s}"], np.nan)
        agg[f"hit_{s}"] = (f"hit_{s}", "sum")
        agg[f"w_{s}"] = (f"w_{s}", "sum")
    return ev.assign(abs_err=(ev.point - ev.actual).abs()).groupby("week").agg(**agg)


def boot(ws, wt, stats, n_boot=C.N_BOOT, seed=C.SEED):
    """Paired week-block bootstrap: the same resampled weeks for source and target."""
    weeks = ws.index.union(wt.index)
    ws, wt = ws.reindex(weeks, fill_value=0), wt.reindex(weeks, fill_value=0)
    rng = np.random.default_rng(seed)
    draws = {k: [] for k in stats}
    for _ in range(n_boot):
        w = np.bincount(rng.integers(0, len(weeks), len(weeks)), minlength=len(weeks))
        S, T = ws.mul(w, axis=0).sum(), wt.mul(w, axis=0).sum()
        for k, fn in stats.items():
            draws[k].append(fn(S, T))
    out = {}
    for k, v in draws.items():
        v = np.array(v)
        out[k] = {"lo": float(np.quantile(v, 0.025)), "hi": float(np.quantile(v, 0.975)), "sd": float(v.std(ddof=1))}
    out["_n_weeks"] = int(len(weeks))
    return out


def by(ev, keys, strats):
    rows = []
    for k, g in ev.groupby(keys):
        for s in strats:
            rows.append({**dict(zip(keys if isinstance(keys, list) else [keys], k if isinstance(k, tuple) else (k,))),
                         "strategy": s, **summary(g.actual, g[f"lo_{s}"], g[f"hi_{s}"], g.point)})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", required=True, choices=["explore", "final"])
    args = ap.parse_args()
    out = C.RESULTS / args.group
    out.mkdir(parents=True, exist_ok=True)
    b = boosters()
    src, _ = predictions("source", b)
    tgt, record = predictions(args.group, b)
    if record:
        with open(out / "access_record.json", "w") as f:
            json.dump(record, f, indent=2)

    cal, budget = src[src.period == "source_cal"], tgt[tgt.period == "target_budget"]
    fits = {"S0": fit_s0(cal), "S1": fit_s1(cal), "S2": fit_s2(budget)}
    fits["S3"] = fit_s3(budget, fits["S0"])
    ev_s = add_intervals(src[src.period == "eval"].copy(), fits, target=False)
    ev_t = add_intervals(tgt[tgt.period == "eval"].copy(), fits, target=True)

    pooled = {"source": {s: summary(ev_s.actual, ev_s[f"lo_{s}"], ev_s[f"hi_{s}"], ev_s.point) for s in ("S0", "S1")},
              "target": {s: summary(ev_t.actual, ev_t[f"lo_{s}"], ev_t[f"hi_{s}"], ev_t.point) for s in STRATS}}
    site_eq = ev_t.groupby("site_id").hit_S0.mean()

    ws, wt = weekly(ev_s, ("S0", "S1")), weekly(ev_t, STRATS)
    cov = lambda X, s: X[f"hit_{s}"] / X.n
    stats = {"primary_change_pp": lambda S, T: 100 * (cov(T, "S0") - cov(S, "S0")),
             "target_gap_S0_pp": lambda S, T: 100 * (cov(T, "S0") - C.NOMINAL),
             "source_gap_S0_pp": lambda S, T: 100 * (cov(S, "S0") - C.NOMINAL),
             "change_S1_pp": lambda S, T: 100 * (cov(T, "S1") - cov(S, "S1"))}
    for s in STRATS:
        stats[f"target_gap_{s}_pp"] = (lambda s_: lambda S, T: 100 * (cov(T, s_) - C.NOMINAL))(s)
        stats[f"target_rel_width_{s}"] = (lambda s_: lambda S, T: T[f"w_{s_}"] / T.load)(s)
    for s in ("S1", "S2", "S3"):
        stats[f"{s}_minus_S0_coverage_pp"] = (lambda s_: lambda S, T: 100 * (cov(T, s_) - cov(T, "S0")))(s)
        stats[f"{s}_over_S0_width_ratio"] = (lambda s_: lambda S, T: T[f"w_{s_}"] / T["w_S0"])(s)
    stats["target_nmae"] = lambda S, T: T.abs_err / T.load
    stats["source_nmae"] = lambda S, T: S.abs_err / S.load
    ci = boot(ws, wt, stats)

    sites = by(ev_t, "site_id", STRATS)
    src_sites = by(ev_s, "site_id", ("S0", "S1"))
    contrasts = []
    for site, g in sites.groupby("site_id"):
        base = g.set_index("strategy").loc["S0"]
        for s in ("S1", "S2", "S3"):
            r = g.set_index("strategy").loc[s]
            contrasts.append({"site_id": site, "contrast": f"{s}-S0", "coverage_pp": 100 * (r.coverage - base.coverage),
                              "width_ratio": r.rel_width / base.rel_width, "n": int(r.n)})
    hor = pd.concat([by(ev_s, "h", ("S0",)).assign(group="source"), by(ev_t, "h", STRATS).assign(group="target")])

    res = {
        "group": args.group, "classification": "exploratory" if args.group == "explore" else "confirmatory (reserved sites)",
        "nominal": C.NOMINAL, "periods": C.PERIODS,
        "source_sites": sorted(ev_s.site_id.unique()), "target_sites": sorted(ev_t.site_id.unique()),
        "pooled": pooled,
        "primary": {"source_coverage_S0": pooled["source"]["S0"]["coverage"],
                    "target_coverage_S0": pooled["target"]["S0"]["coverage"],
                    "target_gap_S0_pp": pooled["target"]["S0"]["gap_pp"],
                    "change_pp": 100 * (pooled["target"]["S0"]["coverage"] - pooled["source"]["S0"]["coverage"]),
                    "ci95": ci["primary_change_pp"]},
        "target_site_equal_weight_coverage_S0": float(site_eq.mean()),
        "s3_lambda": fits["S3"], "s3_capped_sites": capped(fits["S3"]),
        "s2_infinite_bounds": int(sum(np.isinf(v[0]) or np.isinf(v[1]) for v in fits["S2"].values())),
        "budget_rows_by_site": budget.groupby("site_id").size().to_dict(),
        "bootstrap": ci,
    }
    with open(out / "results.json", "w") as f:
        json.dump(res, f, indent=2, default=float)
    sites.to_csv(out / "by_site.csv", index=False, float_format="%.4f")
    src_sites.to_csv(out / "source_by_site.csv", index=False, float_format="%.4f")
    pd.DataFrame(contrasts).to_csv(out / "site_contrasts.csv", index=False, float_format="%.4f")
    hor.to_csv(out / "by_horizon.csv", index=False, float_format="%.4f")

    fig, ax = plt.subplots(figsize=(6, 3.8))
    for (grp, s), d in hor.groupby(["group", "strategy"]):
        ax.plot(d.h + 6, d.coverage, marker="o", ms=2.5, label=f"{grp} {s}", ls="-" if grp == "target" else "--")
    ax.axhline(C.NOMINAL, color="grey", lw=0.8)
    ax.set_xlabel("hours after issue")
    ax.set_ylabel("coverage of the 80% interval")
    ax.set_title(f"{args.group} targets vs source sites", fontsize=9)
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(out / "coverage_by_horizon.png", dpi=120)

    p = res["primary"]
    print(f"[{res['classification']}] source cov {p['source_coverage_S0']:.3f}, target cov {p['target_coverage_S0']:.3f}, "
          f"change {p['change_pp']:+.1f} pp [{p['ci95']['lo']:+.1f}, {p['ci95']['hi']:+.1f}]")
    for s in STRATS:
        t = pooled["target"][s]
        print(f"  {s}: target coverage {t['coverage']:.3f} gap {t['gap_pp']:+.1f} pp, rel width {t['rel_width']:.3f}, "
              f"inf {t['infinite_share']:.3f}")
    print(pd.DataFrame(contrasts).round(3).to_string())


if __name__ == "__main__":
    main()
