import hashlib
import json

import pandas as pd
import pytest

from shiftcal import config as C
from shiftcal import data as D


def test_reserved_sites_refused_without_the_reader():
    reserved = sorted(D.reserved_sites())[0]
    with pytest.raises(PermissionError):
        D.load_columns([f"{reserved}_office_X"])
    with pytest.raises(PermissionError):
        D.weather([reserved])


def test_final_reader_refuses_when_protocol_hash_does_not_match(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "PROTOCOL", tmp_path)
    (tmp_path / "protocol.json").write_text("{}")
    (tmp_path / "FROZEN").write_text("0" * 64)
    assert not D.protocol_is_frozen()
    with pytest.raises(PermissionError):
        D.load_final_columns()
    (tmp_path / "FROZEN").write_text(hashlib.sha256(b"{}").hexdigest())
    assert D.protocol_is_frozen()


def test_groups_are_disjoint_and_use_the_project11_split():
    split = D.site_split()
    src, exp = D.meters_for("source"), D.meters_for("explore")
    assert set(src.site_id) <= set(split["train"])
    assert set(exp.site_id) <= set(split["val"]) | set(split["test"])
    assert not (set(src.site_id) | set(exp.site_id)) & D.reserved_sites()
    assert hashlib.sha256((C.MANIFESTS / "site_split.json").read_bytes()).hexdigest() == \
        "fc488c9dce1866cd7d4ee0696f959c5e3b5824f00642ff63c590783175b76af1"


def test_calibration_windows_come_before_evaluation():
    p = {k: (pd.Timestamp(a), pd.Timestamp(b)) for k, (a, b) in C.PERIODS.items()}
    assert p["train"][1] < p["early_stop"][0] and p["early_stop"][1] < p["source_cal"][0]
    assert p["source_cal"][1] < p["target_budget"][0] and p["target_budget"][1] < p["eval"][0]
    # targets of the last budget issue are the day before the first evaluation issue's target
    assert (p["target_budget"][1] + pd.Timedelta("1D")) < (p["eval"][0] + pd.Timedelta("1D"))


def test_protocol_matches_config():
    proto = C.PROTOCOL / "protocol.json"
    if not proto.exists():
        pytest.skip("protocol not written yet")
    p = json.load(open(proto))
    assert p["nominal"] == C.NOMINAL
    assert {k: tuple(v) for k, v in p["periods"].items()} == C.PERIODS
    assert p["norm_floor_kwh"] == C.NORM_FLOOR_KWH
    assert p["lambda_grid"] == [C.LAMBDA_GRID[0], C.LAMBDA_GRID[-1], 0.01]
    assert p["uncertainty"]["n_boot"] == C.N_BOOT
    for name, digest in p["model_sha256"].items():
        assert hashlib.sha256((C.MODELS / name).read_bytes()).hexdigest() == digest
