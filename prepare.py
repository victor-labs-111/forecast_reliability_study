"""Dense arrays for the source and exploratory sites (never the reserved ones).

    python prepare.py

cache/arrays_<group>.npz: Y (meters x hours), T (sites x hours), meter_site.
"""
import numpy as np

from shiftcal import config as C
from shiftcal.data import dense, load_columns, meters_for, weather


def main():
    C.CACHE.mkdir(exist_ok=True)
    for group in ("source", "explore"):
        meters = meters_for(group)
        wide = load_columns(meters.meter_id.tolist())
        Y, T, ms = dense(wide, meters, weather(sorted(meters.site_id.unique())))
        np.savez(C.CACHE / f"arrays_{group}.npz", Y=Y, T=T, meter_site=ms)
        print(group, Y.shape, f"{np.isnan(Y).mean():.3f} missing", sorted(meters.site_id.unique()))


if __name__ == "__main__":
    main()
