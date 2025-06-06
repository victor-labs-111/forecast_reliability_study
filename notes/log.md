# log

**2025-05-10** same BDG2 archive as energy ops forecast project (md5 checked again). copied the project-11 site split unchanged (sha256 fc488c9d...) and its meter manifest. reserved sites stay unread until the protocol is frozen.

**2025-05-12** readings: WILDS (sites as domains), CQR, Angelopoulos & Bates (exchangeability), covariate-shift / beyond-exchangeability conformal, adaptive conformal. matrix in docs/literature.md.

**2025-05-16** point + quantile models on the source sites, 2016 only (early stopping Nov-Dec 2016) so 2017 Q1 can be the source calibration window. best iterations: point 687, q10 267, q90 132.

**2025-05-21** pilot on the project-11 val/test sites (exploratory): target coverage 0.850 vs source 0.793 -> +5.7 pp. opposite of what I expected. Lamb breaks the few-shot strategies: S2 widths 55x S0, no S3 factor <= 5 -> infinite intervals. Shrew has only 264 scored hours (meters read 0 in 2017).

**2025-05-23** Lamb: several meters with 28-day means of 0.06-0.5 kWh -> scaled residuals in the hundreds. normaliser floor max(mean, 1 kWh) for every strategy. pilot change +7.0 pp.

**2025-05-24** S3 factor capped at 5 and flagged (Lamb still needs more).

**2025-05-27** pilot sensitivity: +5.7 to +8.5 pp leaving one site out, every month positive, building bootstrap [+3.2, +10.6] - wider than the week CI [+5.9, +8.2]. adding the building bootstrap as a robustness check to the protocol.

**2025-05-30** protocol frozen (protocol.json sha256 aa68c73d...). H1: coverage drops on unseen sites. decision rule and uncertainty unit written down before touching the reserved sites.

**2025-06-02** first read of the reserved sites. 45 meters (Cockatoo 20, Crow 5, Peacock 20). change **+7.9 pp [+7.0, +9.0]**, building [+3.7, +12.2] -> H1 contradicted. few-shot: pooled ~0.79 but Crow 0.68 (S2).

**2025-06-03** sensitivity on the final sites: budget 7/14/28 and source window barely matter; every month +6.4 to +10.4 pp.

**2025-06-06** post hoc: coverage vs site nMAE over 18 sites, rho = -0.81. relative width is ~0.32 everywhere -> easy sites over-covered, hard ones under-covered. not in the protocol, labelled exploratory.
