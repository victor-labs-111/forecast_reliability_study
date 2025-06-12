# Interval calibration under site shift: familiar vs unseen buildings

## Abstract

Day-ahead 80% prediction intervals for building electricity were calibrated on 192 meters at 10 familiar sites (Building Data Genome 2) and applied, unchanged, to 45 meters at 3 sites that had been reserved before any modelling. The pre-registered hypothesis - that coverage drops on unseen sites - was **contradicted**. On matched evaluation dates (2017-04-16 to 2017-12-31) and horizons, zero-shot split-conformal coverage was 0.794 on the familiar sites and 0.874 on the unseen ones: +7.9 percentage points (95% week-block bootstrap CI +7.0 to +9.0; building-level bootstrap +3.7 to +12.2). The unseen sites were **over**-covered because they were easier to forecast (nMAE 0.050 vs 0.083). Post hoc, site-level coverage followed forecast difficulty across all 18 scored sites (Spearman rho = -0.81): the intervals have the same relative width everywhere, so easy sites are over-covered and hard ones under-covered, familiar or not. Fourteen days of early target data brought pooled coverage to 0.786-0.793 with intervals about 32% narrower, but not per site: the smallest site (5 meters) fell to 0.68-0.73. Zero-shot conformalised quantile regression gave 0.815 with 34% narrower intervals. The exploratory pilot on six previously inspected sites showed the same reversal (+7.0 pp).

## 1. Question

Do intervals calibrated on familiar buildings keep nominal coverage on buildings at unseen sites, and does a fixed small allowance of early target data help? Conformal guarantees rest on exchangeability (Angelopoulos and Bates 2021), which a change of site breaks; under distribution shift, out-of-distribution performance is usually worse than in-distribution (Koh et al. 2021). Methods exist that restore validity under covariate shift with a likelihood ratio (Tibshirani et al. 2019), bound the loss beyond exchangeability (Barber et al. 2022), or adapt online (Gibbs and Candès 2021); this study measures the size and sign of the effect for a realistic forecasting pipeline instead of assuming it. The literature matrix (`docs/literature.md`) lists what each reading changed in the protocol.

## 2. Methods

The protocol (`protocol/protocol.json`, sha256 `aa68c73d...`) was frozen before the reserved sites were read; the code refuses to read them otherwise.

* **Data**: BDG2 v1.0 cleaned electricity, fixed local clock, as in energy ops forecast project.
* **Sites**: source = the 10 project-11 training sites (192 meters); final targets = Cockatoo, Crow, Peacock, reserved before energy ops forecast project (45 meters, picked by the project-11 rule for unseen sites: hash order, >= 70% of 2017 present, at most 20 per site); exploratory targets = the 6 project-11 validation/test sites (pilot only).
* **Point model**: LightGBM with the project-11 features (same-hour lags, recent level, lagged temperature, calendar; targets scaled by the 28-day mean), fitted on source sites with 2016 issues only; 10%/90% quantile models on the same rows.
* **Issue**: 18:00 on day D for the 24 hours of D+1 (horizons 6-29 h).
* **Windows**: source calibration on 2017-01-01..03-31 issues; target budget 2017-04-01..04-14 (14 days); evaluation 2017-04-15..12-30 issues, identical for source and targets.
* **Strategies**: S0 zero-shot split conformal (per-horizon conformal quantiles of source residuals in units of max(28-day mean, 1 kWh)); S1 zero-shot CQR (Romano et al. 2019); S2 few-shot target conformal (per site and horizon, budget residuals); S3 few-shot rescaled source (one factor per site from the budget).
* **Primary endpoint**: change in coverage (target minus source, S0), percentage points, pooled over meter-hours. Signed gap = coverage - 0.80.
* **Uncertainty**: paired bootstrap over 38 evaluation weeks (same weeks for source and target): days and hours of a building are strongly dependent, and three final sites are too few for a between-site bootstrap. Robustness: building-level bootstrap.

## 3. Results

### 3.1 Primary (confirmatory, reserved sites)

| | source (192 meters) | unseen (45 meters) |
| --- | --- | --- |
| scored meter-hours | 1,158,201 | 271,426 |
| S0 coverage | 0.794 | **0.874** |
| signed gap | -0.6 pp [-1.5, +0.3] | +7.4 pp [+6.3, +8.3] |
| **change, target - source** | | **+7.9 pp [+7.0, +9.0]** (building bootstrap [+3.7, +12.2]) |
| relative width (sum width / sum load) | 0.321 | 0.322 |
| point error, MAE / nMAE | 14.8 kWh / 0.083 | 9.5 kWh / 0.050 |

Decision rule: both intervals lie above 0, so H1 is **contradicted** (robust by the protocol's definition). The change is positive at every horizon (+5.4 to +10.1 pp) and in every month (+6.4 to +10.4 pp).

### 3.2 Strategies on the unseen sites

| strategy | coverage | signed gap [95% CI] | relative width | vs S0: coverage pp / width ratio |
| --- | --- | --- | --- | --- |
| S0 zero-shot conformal | 0.874 | +7.4 [+6.3, +8.3] | 0.322 | - |
| S1 zero-shot CQR | 0.815 | +1.5 [+0.4, +2.5] | 0.213 | -5.8 [-6.4, -5.3] / 0.66 [0.61, 0.72] |
| S2 few-shot target conformal (14 d) | 0.786 | -1.4 [-2.6, -0.3] | 0.216 | -8.8 [-9.2, -8.4] / 0.67 [0.67, 0.68] |
| S3 few-shot rescaled source (14 d) | 0.793 | -0.7 [-2.0, +0.4] | 0.220 | -8.1 [-8.4, -7.8] / 0.68 [0.68, 0.69] |

Per site (coverage):

| site | meters | S0 | S1 | S2 | S3 | S3 factor |
| --- | --- | --- | --- | --- | --- | --- |
| Cockatoo | 20 | 0.854 | 0.800 | 0.822 | 0.821 | 0.86 |
| Crow | 5 | 0.900 | 0.856 | **0.680** | **0.727** | 0.50 |
| Peacock | 20 | 0.887 | 0.823 | 0.772 | 0.778 | 0.62 |

The few-shot strategies fix the pooled number by overshooting in opposite directions per site. Crow, with 5 meters (70 budget residuals per horizon for S2), drops 22 pp below S0 under S2; its S3 factor sits at the bottom of the grid (0.50).

### 3.3 Sensitivity (all pre-specified)

* budget 7 / 14 / 28 days: S2 0.782 / 0.786 / 0.788, S3 0.798 / 0.793 / 0.796 - little effect
* source window 30 vs 90 days: change +7.9 vs +7.9 pp
* leave one target site out: change +6.8 to +9.5 pp
* target meters by completeness: >= 90% of issues usable 0.869 (39 meters), fewer 0.912 (6 meters)

### 3.4 Exploratory pilot (previously inspected sites)

On the six project-11 validation/test sites: S0 coverage 0.864 vs 0.794, change +7.0 pp [+5.9, +8.2] - the same reversal. There, few-shot calibration did not help in aggregate (S2 0.869, S3 0.871) because one site (Lamb) had an unrepresentative budget window: no S3 factor up to 5 covered it. This is why the protocol caps S3 and floors the normaliser; both changes were made before freezing.

### 3.5 Post-hoc (not in the protocol)

Across 18 sites (source, pilot and final; Shrew dropped: 264 scored hours), S0 coverage against site nMAE has Spearman rho = -0.81 (`results/posthoc_difficulty.json`). Relative interval width is 0.30-0.34 at every site. Familiarity does not drive coverage here; forecast difficulty relative to the pooled calibration set does. Among the familiar sites alone coverage ranges from 0.68 (Rat) to 0.94 (Moose).

## 4. Discussion

The negative finding is the main result: the reserved sites did not lose coverage, they gained it, and the pilot sites did the same. "Unseen site" is not a direction of shift; a pooled calibration aims at the average source site, and any new site lands above or below it depending on how predictable its buildings are. Marginal coverage on familiar sites (0.794, close to nominal) hides the same spread among those sites. For a deployment, this argues for per-site (or per-building) calibration once data exist, but the 14-day results show that a short window can be worse than none for a small site. Locally adaptive intervals (S1) were the best zero-shot option: close to nominal and much narrower.

## 5. Limitations

* three final sites (one with 5 meters): the confirmatory result is about these sites; the bootstrap does not generalise to other sites
* one year, one region mix (US and UK), one model family; the clock is fixed (DST not represented)
* coverage is marginal over hours; nothing is claimed about conditional coverage
* "zero history" refers to calibration labels: the point model always uses the target's own past readings
* the S3 grid and cap and the normaliser floor came from the pilot
* the protocol froze before final access, but aggregate clock statistics of the reserved sites had been seen in energy ops forecast project (see §6)

## 6. Disclosures and deviations

* prior inspection: aggregate clock statistics of the reserved sites were computed in energy ops forecast project before the site split was drawn; no coverage, error or model quantity of a reserved site existed before the freeze
* project-11 validation/test sites were reused only as exploratory targets and are reported as such
* deviations from the frozen protocol: none in the analyses. The post-hoc difficulty analysis (§3.5) was added after the confirmatory run and is labelled exploratory. Details: `docs/deviations.md`

## References

1. Miller C. et al. (2020). The Building Data Genome Project 2, energy meter data from the ASHRAE Great Energy Predictor III competition. *Scientific Data* 7, 368. doi:10.1038/s41597-020-00712-x. Data: Zenodo doi:10.5281/zenodo.3887306.
2. Koh P. W., Sagawa S., Marklund H. et al. (2021). WILDS: A Benchmark of in-the-Wild Distribution Shifts. *Proceedings of the 38th ICML*, PMLR 139:5637-5664.
3. Romano Y., Patterson E., Candès E. J. (2019). Conformalized Quantile Regression. arXiv:1905.03222.
4. Angelopoulos A. N., Bates S. (2021). A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification. arXiv:2107.07511.
5. Tibshirani R. J., Barber R. F., Candès E. J., Ramdas A. (2019). Conformal Prediction Under Covariate Shift. arXiv:1904.06019.
6. Barber R. F., Candès E. J., Ramdas A., Tibshirani R. J. (2022). Conformal prediction beyond exchangeability. arXiv:2202.13415.
7. Gibbs I., Candès E. (2021). Adaptive Conformal Inference Under Distribution Shift. arXiv:2106.00170.
