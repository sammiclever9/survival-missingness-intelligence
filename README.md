# Follow-up Lens · Survival & Missingness Intelligence

**Explore online:** [Intelligence Hub](https://sammiclever9.github.io/studios/survival-missingness-intelligence/index.html) · [Launch Studio](https://sammiclever9.github.io/studios/survival-missingness-intelligence/studio.html)

**When a baseline measurement is missing, how much does dropping the record change a survival analysis?** This independent biostatistics project follows 228 adults in the historical North Central Cancer Treatment Group (NCCTG) advanced lung cancer cohort. Its focus is the effect of analytic choices on **who is represented and how uncertain the estimate remains**. It is not a treatment comparison, a clinical prediction system, or an employer-sponsored study.

[Intelligence Hub source](docs/index.html) · [Launch Studio source](docs/studio.html) · [Download the repository](https://github.com/sammiclever9/survival-missingness-intelligence/archive/HEAD.zip)

The dashboard also runs without a server: download the ZIP, extract it, and open **docs/index.html**. No patient records are bundled or displayed.

![Kaplan-Meier survival in 228 adults and adjusted meal-calorie hazard ratios under four missing-data approaches](docs/findings.png)

## What the analysis found

* **Who was followed?** In 228 records, 165 deaths were recorded and 63 people were right-censored. Median survival was **310 days**. Median potential follow-up, estimated by reversing deaths and censoring in the Kaplan-Meier estimator, was **588 days**. These describe different things.
* **What was known at a year?** Estimated survival at day 365 was **40.9%** (pointwise 95% CI **33.9-47.8%**); 65 people remained at risk immediately before that day. Dividing those still observed at one year by the starting cohort would not answer the same question.
* **Who did complete-case analysis leave out?** One record lacked a physician ECOG score and was excluded from all regression models, but retained for the full-cohort survival curve. Of the remaining 227, **47 had missing meal calories**. The complete-case model used 180 participants and 133 deaths; imputation used 227 participants and 164 deaths. Outcomes were never imputed.

| Approach | Records | Deaths | Adjusted hazard ratio per 250 additional meal kcal (95% CI) |
|---|---:|---:|---:|
| Complete-case Cox model | 180 | 133 | 0.984 (0.880-1.101) |
| Multiple imputation, conditional MAR | 227 | 164 | 0.989 (0.888-1.103) |
| Missing calories 20% lower than imputed | 227 | 164 | 0.993 (0.892-1.105) |
| Missing calories 20% higher than imputed | 227 | 164 | 0.988 (0.889-1.097) |

The estimate changed little across these **specific** assumptions. All four intervals are compatible with both lower and higher hazard. This is neither an equivalence test nor evidence about whether a person should change their diet. Missing at random (MAR) is an assumption conditional on the imputation variables, not something the data can prove.

## V1.1: How different would the missing meals have to be?

[Open the interactive sensitivity explorer](https://sammiclever9.github.io/studios/survival-missingness-intelligence/sensitivity.html) · [View the 13 scenarios as a CSV](outputs/sensitivity.csv) · [Read the sensitivity methods](SENSITIVITY.md) · [Download V1.1](https://github.com/sammiclever9/survival-missingness-intelligence/archive/refs/tags/v1.1.0.zip) · [Download V1.0](https://github.com/sammiclever9/survival-missingness-intelligence/archive/refs/tags/v1.0.0.zip)

We held the 227 people and their 164 known deaths fixed. Only the 47 missing calorie measurements changed. We asked what the association would look like if those measurements were systematically lower or higher than their original imputed values. The 13 tested shifts range from -60% to +60% in increments of 10 percentage points.

At -60%, the adjusted hazard ratio per 250 additional kcal was **1.0008** (95% CI 0.9127 to 1.0974). At -50%, it was **0.9989** (0.9068 to 1.1004). The point estimate switches sides in that bracket. **None of the 13 intervals excludes 1.** The grid identifies neither an exact tipping percentage nor a dietary effect. All three original imputation scenarios reproduced without a difference in the stored results.

![Adjusted hazard ratios and pointwise 95% confidence intervals across 13 assumptions about missing meal calories. All intervals span 1.](docs/sensitivity.png)

## Reproduce from a fresh environment

Use **Python 3.12**, a virtual environment, and the pinned dependencies. The first analysis run downloads a public, checksum-verified R data archive; later runs can reuse the private local cache. Code reads only the named teaching cohort. No API key, paid service or R installation is required.

~~~sh
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell instead:
# .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/analyze.py
python src/render.py
python src/sensitivity.py
python src/render_sensitivity.py
python -m unittest discover -s tests -v
~~~

For an offline rerun after acquiring the exact upstream archive, supply its location: **python src/analyze.py --cache /path/to/cancer.rda**. Pass the same **--cache** argument to **src/sensitivity.py**. Refused hashes are intentional. Compare regenerated numeric output rather than asserting bit-for-bit PNG identity across operating systems and BLAS implementations.

| Resource | Purpose |
|---|---|
| [V1.1 audit](outputs/sensitivity.json) · [Release history](CHANGELOG.md) | Shift settings, limits, cap counts, numeric parity checks and release changes |
| [Statistical analysis plan](METHODS.md) | Estimands, model form, diagnostics, assumptions, teaching questions |
| [Source and field dictionary](DATA.md) | Source rights, immutable revision, coded fields and boundaries |
| [Cohort and model results](outputs/results.json) | Machine-readable aggregates; no row-level records |
| [Landmarks](outputs/survival_landmarks.csv) · [Model estimates](outputs/adjusted_associations.csv) | Reusable, human-readable tables |
| [Analysis](src/analyze.py) · [Renderer](src/render.py) · [Tests](tests/test_analysis.py) | Calculation, publication and independent checks |

## How to explain it in an interview

“Some people stopped being observed, while others simply had a missing meal measurement. Those are different statistical problems. I kept the available follow-up when estimating survival and compared dropping incomplete records with repeatedly filling in plausible measurements for the regression. Dropping records excluded 31 known deaths from the otherwise eligible model. The estimated calorie association barely moved; the uncertainty was still wide enough that I would not claim a meaningful direction.”

This historical **adult** cohort illustrates transferable methods, not pediatric outcomes, modern oncology practice, or experience working for the institutions that collected the data.

<details><summary>See the interactive dashboard as rendered</summary>

![Rendered Launch Studio with full-cohort survival curve, risk-set readout, and adjustable analysis method](docs/studio-preview.png)

</details>
