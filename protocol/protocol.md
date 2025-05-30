# Study protocol (v1)

The binding version is `protocol.json`; `FROZEN` holds its sha256. The reserved sites can only be read by `shiftcal.data.load_final_columns()`, which refuses unless that hash matches.

## Question

Do 80% prediction intervals for day-ahead building electricity, calibrated on familiar buildings, keep their coverage on buildings at sites the model has never seen? And does a fixed, small allowance of early data from the new site help?

**H1** (directional, from the WILDS-style expectation that OOD is worse than ID): coverage on unseen sites is lower than on familiar sites. A null or reversed result is a valid outcome and will be reported as such.

## Data and groups

BDG2 v1.0, cleaned electricity, fixed local clock (see energy ops forecast project). Site split from energy ops forecast project, unchanged (`manifests/site_split.json`, sha256 `fc488c9d...`):

* **source** (familiar): the 10 project-11 training sites, the same 192 meters
* **final targets** (confirmatory): Cockatoo, Crow, Peacock - reserved before energy ops forecast project, read here for the first time after this protocol is frozen; meters picked by the project-11 rule for unseen sites
* **exploratory targets**: the 6 project-11 validation/test sites (inspected in energy ops forecast project). Used for the pilot only.

## Design

| item | frozen value |
| --- | --- |
| point model | LightGBM, project-11 features, source sites, fitted on issues 2016-01-28..2016-10-31, early stopping 2016-11-01..2016-12-30 (no 2017 data) |
| quantile models (CQR) | same rows, alpha 0.1 / 0.9 |
| source calibration window | issues 2017-01-01..2017-03-31 (90 days) |
| target-history budget | 14 days: issues 2017-04-01..2017-04-14 (few-shot strategies only) |
| evaluation | issues 2017-04-15..2017-12-30, all 24 horizons, same dates for source and targets |
| nominal coverage | 0.80 |
| scale | residuals and widths in units of max(28-day mean, 1 kWh) |

Strategies: **S0** zero-shot split conformal (per-horizon quantiles of source residuals); **S1** zero-shot CQR; **S2** few-shot target conformal (per site and horizon, from the 14-day budget); **S3** few-shot rescaled source (one factor per site from the budget, grid 0.50-5.00, capped and flagged).

"Zero target history" means no target *labels* are used for calibration. The point model always uses the target meter's own past readings as features (it needs 28 days of telemetry); this is the same for all strategies.

## Endpoints

* **primary**: change in coverage, target minus source, S0, in percentage points, pooled over meter-hours
* secondary: signed gap (coverage - 0.80) per strategy; S1/S2/S3 minus S0; width ratios; per-site results and paired site contrasts; coverage by horizon; point error

## Uncertainty

Primary: paired week-block bootstrap (2000 draws, seed 0). Hours and days of a building are strongly dependent, so hour-level resampling would be too narrow; three final sites are too few for a between-site bootstrap; weeks keep within-week dependence and pair source and target on the same dates. Robustness: building-level bootstrap. Decision: supported if the primary CI is below 0, contradicted if above 0, otherwise inconclusive; called robust only if the building CI agrees in sign. Coverage guarantees of conformal methods assume exchangeability, which shift between sites and dependence between hours break; the study measures coverage instead of assuming it.

## Sensitivity (all reported, whatever they show)

Budget 7/14/28 days; source window 30/90 days; month; leave one target site out; building bootstrap; target meters by completeness.

## Pilot (exploratory, project-11 val/test sites)

Change +7.0 pp (week CI +5.9 to +8.2; building CI +3.2 to +10.6): the unseen sites were **over**-covered, the opposite of H1. Changes made because of the pilot, before freezing: the 1 kWh normaliser floor, the S3 cap, the building bootstrap as a robustness check.

## Prior inspection

Aggregate clock statistics of the reserved sites were computed in energy ops forecast project before the split was drawn (see `protocol.json`). No coverage, error or model quantity of a reserved site had been computed before this freeze.

## Readings

`docs/literature.md` lists what was read and what each item changed.
