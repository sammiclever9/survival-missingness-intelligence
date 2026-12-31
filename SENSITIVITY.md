# How to reproduce and explain the missing-calorie sensitivity study

## Research question and design

If the missing meal measurements differed systematically from their predictive mean matching values, would the sign or precision of the adjusted calorie association change? This is an extension of the original retrospective Cox model, not a new population, exposure or outcome. It compares model-based associations among people sharing modeled age, source-coded sex and physician ECOG performance score. A 250-kcal contrast is not a prescription or an absolute change in death risk.

We specified 13 settings before fitting the extended grid: -60% to +60%, in steps of 10 percentage points. This extends the original -20% and +20% scenarios in both directions while keeping imputed intake positive. The deliberately broad range is a stress test, not a confidence interval for an unknown shift or a range elicited from clinicians.

## Procedure

1. Load only the lung cohort from the original checksum-verified archive. Of 228 adults, one lacked ECOG and is excluded from every adjusted model. In the remaining 227 records, 164 deaths are observed, 180 meal values are recorded and 47 are missing. Retain time, event status and all other recorded covariates without modification.
2. Generate the original 40 conditional-MAR predictive mean matching draws once (seed 20261231). Age, sex, ECOG, observed event indicator and the Nelson-Aalen cumulative hazard enter the imputation model. Select each replacement from five nearby donors as specified in [the original methods](METHODS.md). Reuse the same draws at every grid point so different random donors do not drive scenario contrasts.
3. Multiply only originally missing meal values by 1 + shift/100. Bound each shifted value below at 0.8 times the observed eligible minimum and above at 1.2 times the observed eligible maximum. The observed range is 96 to 2,600 kcal, so the limits are 76.8 and 3,120 kcal. The limits contain the entire possible V1 donor range at -20%, 0% and +20% without clipping. They are mechanical guardrails chosen for comparability, not validated biological limits. Capping at the extremes means the change for a particular imputed value can be smaller than its nominal shift.
4. Fit the same Cox model on each completed dataset, with Efron's handling of tied deaths. For each grid setting, pool the 40 calorie log coefficients; add the average within-imputation variance to (1 + 1/40) times the sample variance of the log coefficients. Use the original Rubin t reference on the log scale and exponentiate the estimate and endpoints. The 520 fits yield 13 estimates of the same target association under different completed-data distributions, not 520 independent cohorts. We do not pool across scenarios, fit a line through them or conduct 13 independent tests.
5. Compare the HR, both limits, log-scale standard error, and added between-imputation variance share against stored V1 values at all three original anchors (absolute tolerance 0.0000001). Require the original denominators and zero capping at all anchors. In the pinned run every numeric difference was zero. Cap counts are calculated across 47 missing records times 40 draws per scenario: these are **counts of imputed values**, not counts of distinct people. They range from 0 to 64 of 1,880 (3.40%).

## Results and interpretation

| Shift | Adjusted HR | Pointwise 95% CI | Values capped, lower / upper |
|---:|---:|:---:|---:|
| -60% | 1.0008 | 0.9127 to 1.0974 | 20 / 0 |
| -50% | 0.9989 | 0.9068 to 1.1004 | 17 / 0 |
| -20% | 0.9927 | 0.8918 to 1.1051 | 0 / 0 |
| 0% | 0.9895 | 0.8875 to 1.1031 | 0 / 0 |
| +20% | 0.9877 | 0.8890 to 1.0973 | 0 / 0 |
| +50% | 0.9866 | 0.8965 to 1.0858 | 0 / 64 |
| +60% | 0.9866 | 0.8997 to 1.0819 | 0 / 64 |

The direction of the point estimate changes between -60% and -50% on the tested grid. The smallest estimate occurs at +50%, not +60%, so do not infer a perfectly monotone trend. All 13 pointwise intervals span 1. The grid does not locate an exact crossing between the sampled points, equivalence, the true missingness process, or a treatment effect. Informative censoring, omitted disease and center characteristics, possible nonlinear relations, the excluded ECOG record, and a shift that differs by prognosis could change the result. The intervals are conditional on each scenario; they are not a simultaneous band and do not quantify uncertainty about which assumption is correct. A historical advanced lung cancer cohort does not establish transportability to other populations.

## Run and audit

Install the [pinned packages](requirements.txt). Run the commands below from the repository root. The optional local input archive is private and excluded from the repository. Without a cache argument the analysis fetches the original pinned archive if necessary. The new analysis reads V1 results to check anchor reproduction but never writes them.

~~~sh
python src/sensitivity.py --cache /path/to/cancer.rda
python src/render_sensitivity.py
python -m unittest discover -s tests -v
~~~

- [Scenario CSV](outputs/sensitivity.csv): shift, population and deaths, imputation count, HR, interval, log standard error, added between-imputation variance share, cap counts, denominator, fraction and null inclusion.
- [Audit JSON](outputs/sensitivity.json): same aggregates plus the source fingerprint, seed, observed limits, design bounds and anchor validation. No patient rows, individual outcomes or donor assignments are published.
- [Offline explorer source](docs/sensitivity.html): the chart, table and selected-scenario readout use the same released aggregate results. Extract the repository ZIP before opening the HTML.
- [PNG figure](docs/sensitivity.png): each bar shows uncertainty at one tested scenario. There is no interpolation between grid points.

## Interview questions and answers

**What did the wider grid reveal that the original analysis missed?** The three original point estimates fell below 1. At the most extreme negative shift the point estimate moved just above 1, from 0.9989 at -50% to 1.0008 at -60%. Reporting that direction switch without its interval would be misleading: every interval remained compatible with associations in either direction.

**Why keep the same imputed datasets for every scenario?** Holding donor draws fixed isolates the change in assumption from extra random variation due to reseeding. Sampling variability and uncertainty about missing values within a scenario are still reflected in its pooled interval.

**Why cap the replacements, and did the caps drive the anchor results?** The limits prevent large multipliers from moving donor values far outside the teaching data's scale. They preserve every possible value at the three original settings. No anchor was clipped. The caps did affect up to 3.40% of imputed values at the higher shifts, so the extreme scenarios describe this bounded design, not an unrestricted percentage shift.

**Can you identify the actual missingness mechanism or prove there is no effect?** No. Unrecorded values are not observed. Sensitivity analysis asks what follows under explicit alternatives. An interval spanning 1 does not show equivalence, and this adjusted association does not establish a dietary intervention effect.
