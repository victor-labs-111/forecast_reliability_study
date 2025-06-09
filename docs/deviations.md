# Deviations, changes and findings that contradict expectations

## Before the freeze (pilot on exploratory sites)

| change | why | effect |
| --- | --- | --- |
| residuals and widths in units of max(28-day mean, 1 kWh) instead of the raw mean | near-zero meters (Lamb, mean 0.06-0.5 kWh) gave scaled residuals in the hundreds and S2 widths 55x S0 at Lamb | S2 width ratio at Lamb 55.7 -> 16.6; all strategies use the same rule |
| S3 factor capped at 5.00 and flagged | no factor on the grid covered Lamb's budget window -> 22% infinite intervals | Lamb capped in the pilot; no final site needed the cap |
| building-level bootstrap added as robustness check | the week-block CI ignores between-building variation (pilot: week CI width 2.3 pp, building CI width 7.4 pp) | decision called robust only if both agree |

## After the freeze

* no change to data, sites, model, windows, budget, nominal level, strategies or the primary analysis
* added post hoc: `posthoc_difficulty.py` (coverage vs site nMAE across 18 sites), labelled exploratory everywhere

## Findings against expectations

* H1 contradicted: unseen sites were over-covered (+7.9 pp), also in the pilot (+7.0 pp)
* few-shot calibration fixed the pooled coverage but made the smallest final site (Crow, 5 meters) much worse (S2 0.680)
* in the pilot the few-shot strategies did not help at all in aggregate (Lamb's budget window)
* Shrew (pilot) could not be scored: its meters read 0 kWh in 2017 (264 scored hours)

## Prior inspection

Aggregate clock statistics (load-profile timing, missing share at the spring clock change, temperature peak hour) of the reserved sites were computed in energy ops forecast project before the split existed. No forecast, residual, coverage or error of a reserved site was computed before the freeze.
