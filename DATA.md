# Provenance and field dictionary

**Experiment type:** secondary analysis of a real, historical teaching cohort; no synthetic patients and no patient-level exports.  
**Origin:** North Central Cancer Treatment Group, advanced lung cancer. See [Loprinzi et al., JCO 1994](https://pubmed.ncbi.nlm.nih.gov/8120560/), [package codebook](https://stat.ethz.ch/R-manual/R-devel/library/survival/html/lung.html) and [the upstream source package](https://cran.r-project.org/package=survival). This project uses the teaching object, not a reconstruction of the original paper's full analysis population or variables.

**Pinned input:** the named object **lung** from the upstream [cancer.rda archive at revision 645743f](https://raw.githubusercontent.com/therneau/survival/645743ffb18180d16cdba7cb83cb71c4d4cfd448/data/cancer.rda). Verified SHA-256: **31f15835cfc5cb7c3b1ba0556acc4c9a34f4ab318cb2a28ba47b2a6045cd773f**. A change in bytes stops the run. The [upstream DESCRIPTION at that revision](https://github.com/therneau/survival/blob/645743ffb18180d16cdba7cb83cb71c4d4cfd448/DESCRIPTION) identifies survival 3.5-8 and **LGPL (≥ 2)** for the package. The package [copyright notice](https://github.com/therneau/survival/blob/master/inst/COPYRIGHTS) applies to upstream software. The dataset documentation does not specify a separate dataset license. Accordingly, no source data or extract is redistributed here; reproduction retrieves the public teaching object from its original package. References and aggregated outputs are provided, not a license to republish individual records.

| Source field | Meaning | Missing / 228 | Use |
|---|---|---:|---|
| time | Days of survival observation | 0 | Time to death or last follow-up |
| status | 1 = censored; 2 = recorded death | 0 | event = 1 only for 2 |
| age | Years | 0 | Cox contrast per 10 years |
| sex | Male = 1, female = 2, as recorded historically | 0 | Cox covariate; not a gender identity measure |
| ph.ecog | Physician-rated performance, 0–4 (higher = poorer function) | 1 | Cox contrast per 1 point; exclude missing in regression |
| meal.cal | Calories consumed at meals, in recorded kcal units | 47 | Focal measure; model per 250 kcal. Not total daily intake |
| inst | Institution code | 1 | Inspected for completeness; not fitted or released |
| ph.karno | Physician Karnofsky score, 0–100 | 1 | Not fitted |
| pat.karno | Patient Karnofsky score, 0–100 | 3 | Not fitted |
| wt.loss | Weight loss in last six months (pounds) | 14 | Not fitted; negative values are not recoded to missing |

The loader verifies the input fingerprint, record count, expected fields, positive follow-up times, complete time/status/age/sex, event and sex coding, plausible recorded ECOG codes, and positive nonmissing meal calories. Outcome recoding is explicit: feeding raw 1/2 status codes to a 0/1 model is an error. An actual negative recorded weight change is not evidence of missingness.

We publish curves on a 15-day grid, six tabulated landmarks, aggregate missingness, adjusted contrasts and diagnostics. The dashboard contains no person-specific covariate row, individual event timeline, synthetic identity, personal information, or risk calculator.
