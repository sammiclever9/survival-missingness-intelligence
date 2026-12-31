# Statistical methods and checks

## 1. Questions, denominators and censoring

* **Descriptive estimand:** the full cohort's probability of surviving beyond time t under independent right censoring. Compute Kaplan–Meier at 0, 90, 180, 270, 365 and 540 days. Multiply (1 − deaths / number at risk) at each distinct event time. People censored on an event day count as at risk just before that time; no one is treated as having died merely because their observation stopped. Use Greenwood log–log pointwise 95% intervals. They quantify sampling uncertainty, not unmeasured confounding or informative censoring.
* **Follow-up:** reverse Kaplan–Meier treats censoring times as events and deaths as censored. Its median is a follow-up summary, not a survival quantile. The dashboard truncates visual exploration at 540 days to avoid emphasizing the sparse tail; medians and model fits use all follow-up.
* **Missingness slices:** separate curves for records with and without recorded meal calories use the 228-record descriptive population. The slice with a recorded meal value has 181 records, while the complete-case model has 180 because of one missing ECOG. Differences between slices do not demonstrate why measurements were missing.
* **Association:** the proportional-hazards coefficient for meal calories, scaled to a 250-kcal contrast at the same modeled age, source-coded sex and ECOG. No treatment variable is analyzed. Hazard is an instantaneous event rate, not an absolute risk, and the ratio is not an effect of a dietary intervention.

## 2. Cox and missing-data workflow

1. Exclude the one person missing ECOG **only for regression** (227 eligible). Treat age per 10 years, ECOG per point and recorded calories per 250 kcal as linear on the log-hazard scale. Code female vs male according to the source. Use Efron's handling of tied death times and the observed-information covariance, without institution clustering.
2. Fit the reference model in 180 complete cases, without filling values. Complete-case restrictions may change the analytic population and can bias estimates under some missingness mechanisms.
3. In each of 40 imputations, use predictive mean matching for the single incomplete meal variable. Estimate a linear predictor with age, sex, ECOG, event indicator and marginal Nelson–Aalen cumulative hazard at each person's observed time. Match each missing row's *posterior-draw* expected value to the five nearest *fitted* observed means, then randomly draw one observed donor. Donor selection preserves the empirical measurement support in the base imputation, not the true missing values. Including the outcome here is appropriate for estimating an association retrospectively; these are not deployable prospective predictions. This is a practical approximate imputation model, not a joint likelihood. Seed = 20261231.
4. Refit the same Cox model for each completed dataset. Pool log coefficients and variance via Rubin's rules (total = average within + (1+1/m) between). Exponentiate only after forming intervals on the log scale. For multiple imputation use conventional Rubin t degrees of freedom with a large complete-data reference; complete-case intervals use the standard normal approximation. The reported between-variance share is the added between-imputation component divided by total variance; it is **not** a percentage of records missing. For complete cases it is zero by construction.
5. Holding each donor draw fixed, multiply only the **originally missing** values by 0.8 or 1.2. Observed values are unmodified. Pool each scenario separately. These are illustrative departures from the base assumption, not formal bounds, evidence for MAR, or an estimate of the missing-not-at-random mechanism. Imputing meals does not remedy the one omitted ECOG or any measurement or selection bias.

## 3. Model checking

A two-period likelihood-ratio diagnostic checks a specific non-proportionality alternative in the complete-case model: all four covariate associations may change after day 180. Split rows into non-overlapping counting-process intervals, then verify the unsplit and no-interaction split models have equal log likelihood before testing interactions. The late interval is opened strictly after the cut so an event on the boundary is not counted twice. There were 51 early and 82 late events: LR = **4.717**, 4 df, **p = 0.318**. This coarse exploratory check is not proof of proportionality, not an imputation-pooled diagnostic, and may miss smooth changes.

Complete-case apparent Harrell-style concordance = **0.628**. We compare pairs where the earlier time is an observed death and the other time is strictly later. A tie in risk scores counts one half; equal follow-up times are excluded by definition. This uses the fitting data, is optimistic, and measures ranking rather than calibration or causal validity. No validated individual risk score or out-of-sample metric is claimed.

## 4. Limits and extension

The case series is historical and selected. Differences between institutions, dietary measurement error, unmeasured disease characteristics, nonlinear age/ECOG/calorie effects, censoring associated with prognosis, and the missingness mechanism remain unresolved. Independent censoring, linearity, proportional hazards and conditional MAR are substantive assumptions, not consequences of passing code tests. The intervals do not account for center clustering or model-selection uncertainty. The results are not contemporary absolute-risk estimates and should not be generalized to children, another institution, or a treatment decision. An extension could pre-specify nonlinear terms, site-sensitive variance estimates, more imputation auxiliaries and alternate censoring assumptions.

**Teaching prompts:** (1) Why do 65 at risk on day 365 not mean 65/228 survived a year? People censored earlier leave the risk set without becoming known deaths. (2) Why is potential follow-up longer than median survival? The estimators target different time distributions. (3) Does an interval crossing 1 show the variable has no relationship to outcome? No: both directions remain compatible at this precision.

## Sources

* [Original NCCTG study: Loprinzi et al. (1994)](https://pubmed.ncbi.nlm.nih.gov/8120560/) and [survival::lung codebook](https://stat.ethz.ch/R-manual/R-devel/library/survival/html/lung.html).
* [Kaplan and Meier (1958), nonparametric estimation from incomplete observations](https://doi.org/10.1080/01621459.1958.10501452).
* [Cox (1972), regression models and life-tables](https://doi.org/10.1111/j.2517-6161.1972.tb00899.x).
* [White and Royston (2009), imputing missing covariates for the Cox model](https://pmc.ncbi.nlm.nih.gov/articles/PMC2998703/).
* [Morris, White and Royston (2014), predictive mean matching and donor choices](https://pmc.ncbi.nlm.nih.gov/articles/PMC4051964/).
* [Rubin (1987), Multiple Imputation for Nonresponse in Surveys](https://doi.org/10.1002/9780470316696).

## V1.1 extension

The [sensitivity study](SENSITIVITY.md) holds this cohort and imputation model fixed while comparing 13 bounded shifts of the missing meal measurements. Its outputs are separate from the V1 results above.
