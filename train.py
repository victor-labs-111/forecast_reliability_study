"""Point and quantile models on the source sites, 2016 only.

    python train.py

Same features and parameters as energy ops forecast project, but early stopping uses Nov-Dec
2016 instead of 2017, so no 2017 source data touches the models (2017 Q1 is
the source calibration window). Writes models/{point,q10,q90}.txt and
results/train_report.json.
"""
import json

import numpy as np

from shiftcal import config as C
from shiftcal.data import meters_for, period_days
from shiftcal.features import build
from shiftcal.models import train_all


def main():
    meters = meters_for("source")
    a = np.load(C.CACHE / "arrays_source.npz")
    d_fit, d_es = period_days("train"), period_days("early_stop")
    f_fit = build(a["Y"], a["T"], a["meter_site"], d_fit)
    f_es = build(a["Y"], a["T"], a["meter_site"], d_es)
    boosters, info = train_all(f_fit, f_es, d_fit, d_es, meters)
    C.MODELS.mkdir(exist_ok=True)
    for name, b in boosters.items():
        b.save_model(str(C.MODELS / f"{name}.txt"), num_iteration=b.best_iteration)
    with open(C.RESULTS / "train_report.json", "w") as f:
        json.dump(info, f, indent=2)
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
