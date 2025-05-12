# Literature matrix

Read before writing the protocol (pages checked on arXiv / PMLR / Nature for title, authors and dates). "Used for" says what each one changed in the protocol.

| # | reference | what it gives | assumption that matters here | used for |
| --- | --- | --- | --- | --- |
| 1 | Miller et al. (2020), The Building Data Genome Project 2, energy meter data from the ASHRAE Great Energy Predictor III competition. *Scientific Data* 7, 368. doi:10.1038/s41597-020-00712-x | the data: 1,636 buildings, 19 sites, hourly 2016-2017; local timestamps; cleaning steps | timestamps local (DST not documented); cleaned file still has zero readings | fixed clock; normaliser floor for near-zero meters |
| 2 | Koh et al. (2021), WILDS: A Benchmark of in-the-Wild Distribution Shifts. ICML 2021, PMLR 139:5637-5664 | ID vs OOD evaluation with held-out domains; OOD performance below ID on every dataset | the shift is defined by domain (here: site), test domains disjoint from training | sites as domains; familiar (source) vs unseen (target) on the same dates; reserved sites as the OOD test |
| 3 | Romano, Patterson, Candès (2019), Conformalized Quantile Regression. arXiv:1905.03222 | conformal correction of quantile-regression intervals; width adapts to the input | finite-sample marginal coverage needs exchangeable calibration and test data | strategy S1 (zero-shot CQR with LightGBM quantile models) |
| 4 | Angelopoulos and Bates (2021, v6 2022), A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification. arXiv:2107.07511 | split-conformal recipe, the (n+1) finite-sample quantile, conformal under shift | coverage is guaranteed only under exchangeability; marginal, not conditional | S0 / S2 quantile ranks; endpoint stated as marginal coverage; no guarantee claimed across sites or for dependent hours |
| 5 | Tibshirani, Barber, Candès, Ramdas (2019), Conformal Prediction Under Covariate Shift. arXiv:1904.06019 | weighted conformal stays valid under covariate shift if the likelihood ratio is known or estimated | covariate shift only (same p(y given x)); needs density-ratio estimate | not implemented (site shift is not only covariate shift; ratio estimation out of scope) - noted as future work |
| 6 | Barber, Candès, Ramdas, Tibshirani (2022, v5 2023), Conformal prediction beyond exchangeability. arXiv:2202.13415 | weighted / non-symmetric conformal; coverage loss bounded by how far data are from exchangeable | - | framing: expect a coverage gap under site shift and time dependence; reason to measure, not assume, the gap |
| 7 | Gibbs and Candès (2021), Adaptive Conformal Inference Under Distribution Shift. arXiv:2106.00170 | online tracking of one parameter keeps long-run coverage under shift | needs a stream of labelled feedback | motivates S3 (one factor per site from early target data); online version left out because the budget is fixed |

## Gap this study looks at

The references give methods and guarantees; none of them measures, on building electricity, how much day-ahead interval coverage moves when calibration learned on one set of buildings is applied to buildings at other sites, nor how much a fixed small amount of early target data buys. That measurement - including a null or reversed result - is the contribution; it is an empirical check, not a new method.
