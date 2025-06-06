"""POST-HOC (not in the protocol): does a site's S0 coverage follow how hard
it is to forecast? One point per site, all three groups.

    python posthoc_difficulty.py   (after study.py for both groups)
"""
import json

import pandas as pd
from scipy.stats import spearmanr

from shiftcal import config as C


def main():
    rows = []
    src = pd.read_csv(C.RESULTS / "final" / "source_by_site.csv")
    rows.append(src[src.strategy == "S0"].assign(group="source"))
    for g in ("explore", "final"):
        d = pd.read_csv(C.RESULTS / g / "by_site.csv")
        rows.append(d[d.strategy == "S0"].assign(group=g))
    t = pd.concat(rows)[["group", "site_id", "n", "coverage", "nmae", "rel_width"]]
    t = t[t.n >= 1000]                      # Shrew: 264 scored hours (meters read 0 kWh in 2017)
    rho, p = spearmanr(t.nmae, t.coverage)
    t.to_csv(C.RESULTS / "posthoc_difficulty.csv", index=False, float_format="%.4f")
    out = {"label": "post-hoc, exploratory", "sites": len(t), "spearman_rho_nmae_vs_coverage": float(rho), "p_value": float(p),
           "note": "sites with n < 1000 scored hours dropped (Shrew)"}
    with open(C.RESULTS / "posthoc_difficulty.json", "w") as f:
        json.dump(out, f, indent=2)
    print(t.sort_values("nmae").round(3).to_string(index=False))
    print(out)


if __name__ == "__main__":
    main()
