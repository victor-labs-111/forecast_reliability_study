"""Paths and the study design. The values that the protocol freezes are
repeated in protocol/protocol.json; tests check the two agree."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BDG2 = Path(os.environ.get("BDG2_DIR", ROOT / "data" / "bdg2"))
CACHE = ROOT / "cache"          # dense arrays (git-ignored)
MODELS = ROOT / "models"
RESULTS = ROOT / "results"
MANIFESTS = ROOT / "manifests"
PROTOCOL = ROOT / "protocol"

# fixed local clock, as in energy ops forecast project
START = "2016-01-01"
N_HOURS = 17544
ISSUE_HOUR = 18
TELEMETRY_DELAY_H = 2
WEATHER_DELAY_H = 1

NOMINAL = 0.80
ALPHA = 1 - NOMINAL

PERIODS = {  # issue dates, inclusive
    "train": ("2016-01-28", "2016-10-31"),          # point / quantile models, source sites
    "early_stop": ("2016-11-01", "2016-12-30"),
    "source_cal": ("2017-01-01", "2017-03-31"),     # 90 days of source residuals
    "target_budget": ("2017-04-01", "2017-04-14"),  # 14 days of early target data (few-shot only)
    "eval": ("2017-04-15", "2017-12-30"),           # same dates for source and targets
}
MIN_RECENT_COVERAGE = 0.5   # model-eligible issue/meter pairs, as in energy ops forecast project
# residuals and widths are scaled by max(28-day mean, NORM_FLOOR_KWH): meters
# with a near-zero recent mean gave scaled residuals in the hundreds (pilot)
NORM_FLOOR_KWH = 1.0
LAMBDA_GRID = tuple(round(0.5 + 0.01 * i, 2) for i in range(451))   # 0.50 .. 5.00
N_BOOT = 2000
SEED = 0

# final-site meter pick (same rule and salt as energy ops forecast project used for val/test sites)
METER_SALT = "dayahead-ops/meter-pick/v1"
METERS_PER_SITE = 20
MIN_COVERAGE_2017 = 0.7
