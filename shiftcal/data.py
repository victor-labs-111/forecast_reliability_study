"""Sites, meters and dense hourly arrays.

groups
  source   project-11 training sites (familiar buildings)
  explore  project-11 validation + test sites: already inspected in
           energy ops forecast project, so anything measured on them is exploratory
  final    the 3 sites reserved before energy ops forecast project; only readable once the
           protocol is frozen (see load_final_columns)
"""
import hashlib
import json

import numpy as np
import pandas as pd

from . import config as C

GROUP_SPLITS = {"source": ("train",), "explore": ("val", "test")}


def site_split():
    with open(C.MANIFESTS / "site_split.json") as f:
        return json.load(f)


def reserved_sites():
    return set(site_split()["reserved_project12"])


def site_of(meter_id):
    return meter_id.split("_")[0]


def day_index(date):
    return int((pd.Timestamp(date) - pd.Timestamp(C.START)) // pd.Timedelta("1D"))


def period_days(name):
    a, b = C.PERIODS[name]
    return np.arange(day_index(a), day_index(b) + 1)


def protocol_is_frozen():
    """protocol/FROZEN holds the sha256 of protocol/protocol.json."""
    frozen, proto = C.PROTOCOL / "FROZEN", C.PROTOCOL / "protocol.json"
    if not frozen.exists() or not proto.exists():
        return False
    return frozen.read_text().split()[0] == hashlib.sha256(proto.read_bytes()).hexdigest()


def meters_for(group):
    if group == "final":
        return pd.read_csv(C.MANIFESTS / "meters_final.csv")
    m = pd.read_csv(C.MANIFESTS / "meters_p11.csv")
    return m[m.split.isin(GROUP_SPLITS[group])][["meter_id", "site_id"]].reset_index(drop=True)


def _csv_columns(path):
    return pd.read_csv(path, nrows=0).columns


def load_columns(columns, allow_reserved=False):
    """Cleaned electricity for the given meter columns (timestamp first)."""
    path = C.BDG2 / "data/meters/cleaned/electricity_cleaned.csv"
    if not allow_reserved and {site_of(c) for c in columns} & reserved_sites():
        raise PermissionError("reserved sites can only be read through load_final_columns()")
    return pd.read_csv(path, usecols=["timestamp"] + list(columns), parse_dates=["timestamp"])


def load_final_columns():
    """All electricity columns of the reserved sites - refused unless the
    protocol is frozen."""
    if not protocol_is_frozen():
        raise PermissionError("protocol not frozen: protocol/FROZEN must hold the sha256 of protocol.json")
    path = C.BDG2 / "data/meters/cleaned/electricity_cleaned.csv"
    cols = [c for c in _csv_columns(path) if c != "timestamp" and site_of(c) in reserved_sites()]
    return load_columns(cols, allow_reserved=True)


def pick_final_meters(wide):
    """Same rule as energy ops forecast project for unseen sites: hash order, >= 70% of 2017."""
    cov = wide[wide.timestamp.dt.year == 2017].iloc[:, 1:].notna().mean()
    rows = []
    for site in sorted(reserved_sites()):
        cands = sorted((c for c in wide.columns[1:] if site_of(c) == site),
                       key=lambda m: hashlib.sha256(f"{C.METER_SALT}:{m}".encode()).hexdigest())
        ok = [m for m in cands if cov[m] >= C.MIN_COVERAGE_2017][:C.METERS_PER_SITE]
        rows += [{"meter_id": m, "site_id": site, "coverage_2017": round(float(cov[m]), 4)} for m in ok]
    return pd.DataFrame(rows)


def weather(sites, allow_reserved=False):
    if not allow_reserved and set(sites) & reserved_sites():
        raise PermissionError("reserved-site weather only after the protocol is frozen")
    w = pd.read_csv(C.BDG2 / "data/weather/weather.csv", parse_dates=["timestamp"])
    w = w[w.site_id.isin(sites)]
    return w.groupby(["site_id", "timestamp"], as_index=False).airTemperature.mean()   # repeated autumn hour


def dense(wide, meters, wx):
    """Y (n_meters, N_HOURS) kWh, T (n_sites, N_HOURS) air temperature, meter_site."""
    t = pd.date_range(C.START, periods=C.N_HOURS, freq="h")
    assert (wide.timestamp.values == t.values).all()
    Y = wide[meters.meter_id].to_numpy(np.float32).T
    sites = sorted(meters.site_id.unique())
    T = np.full((len(sites), C.N_HOURS), np.nan, np.float32)
    for i, s in enumerate(sites):
        w = wx[wx.site_id == s].set_index("timestamp").airTemperature.reindex(t)
        T[i] = w.to_numpy(np.float32)
    meter_site = meters.site_id.map({s: i for i, s in enumerate(sites)}).to_numpy()
    return Y, T, meter_site
