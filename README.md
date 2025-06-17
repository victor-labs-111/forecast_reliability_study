# site-shift-intervals

Research study: do 80% day-ahead prediction intervals for building electricity, calibrated on familiar buildings, keep their coverage on buildings at **unseen sites**? And what do 14 days of early data from the new site buy? Builds on my energy ops forecast project (day-ahead service, BDG2) and the camera-shift project.

**Answer (confirmatory, 3 reserved sites): no loss of coverage - the opposite.** Zero-shot split-conformal coverage was 0.794 on the familiar sites and **0.874** on the unseen ones, **+7.9 pp** (95% week-block CI +7.0 to +9.0; building bootstrap +3.7 to +12.2). The pre-registered hypothesis (coverage drops) is contradicted. The unseen sites were easier to forecast (nMAE 0.050 vs 0.083); post hoc, coverage follows forecast difficulty across all 18 scored sites (Spearman rho = -0.81), because the intervals have the same relative width everywhere.

| unseen sites (45 meters, 271k meter-hours) | coverage | gap (pp) | relative width |
| --- | --- | --- | --- |
| S0 zero-shot split conformal | 0.874 | +7.4 | 0.322 |
| S1 zero-shot CQR | 0.815 | +1.5 | 0.213 |
| S2 few-shot target conformal, 14 days | 0.786 | -1.4 | 0.216 |
| S3 few-shot rescaled source, 14 days | 0.793 | -0.7 | 0.220 |

Few-shot calibration fixes the pooled number but not each site: the smallest site (Crow, 5 meters) falls to 0.680 (S2) / 0.727 (S3).

* report: [`docs/report.md`](docs/report.md) (abstract, methods, results, limitations, references)
* protocol (frozen before the reserved sites were read): [`protocol/protocol.md`](protocol/protocol.md), binding [`protocol/protocol.json`](protocol/protocol.json), hash in `protocol/FROZEN`
* literature matrix: [`docs/literature.md`](docs/literature.md); deviations and contradicting findings: [`docs/deviations.md`](docs/deviations.md)
* results: `results/final/` (confirmatory), `results/explore/` (pilot on previously inspected sites - exploratory), `results/posthoc_difficulty.*` (post hoc)

## Running

```
python -m venv .venv && . .venv/bin/activate        # python 3.12.10
pip install -r requirements.txt
# BDG2 v1.0 at data/bdg2 (see data/README.md)
python prepare.py                       # source + exploratory arrays (never the reserved sites)
python train.py                         # point + quantile models, 2016 only
python study.py --group explore         # pilot
python sensitivity.py --group explore
python study.py --group final           # refuses unless protocol/FROZEN matches protocol.json
python sensitivity.py --group final
python posthoc_difficulty.py
pytest
```

About 3 minutes on 2 CPU cores.

`shiftcal/data.py` raises `PermissionError` for any reserved-site column or weather unless it is read through `load_final_columns()`, which checks the protocol hash. `shiftcal/features.py` is copied from the project-11 repo.
