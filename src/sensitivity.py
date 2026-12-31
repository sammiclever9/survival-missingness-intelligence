"""Stress-test the V1 calorie association across 13 fixed missing-value shifts."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from analyze import M, METHODS, ROOT, SEED, SHA, TERMS, cohort, fit, imputed_meals, pool

SHIFTS = tuple(range(-60, 61, 10))
ANCHORS = {-20: METHODS[2], 0: METHODS[1], 20: METHODS[3]}
TOL = 1e-7


def shift_missing(draw, missing, pct, low, high):
    """Multiply donor values only where originally missing, then cap at fixed limits."""
    if pct not in SHIFTS or not 0 < low < high:
        raise ValueError("Invalid grid point or bounds")
    out = np.array(draw, dtype=float, copy=True)
    raw = out[missing] * (1 + pct / 100)
    out[missing] = np.clip(raw, low, high)
    return out, int((raw < low).sum()), int((raw > high).sum())


def run(cache, target, baseline_path):
    d = cohort(cache)
    elig = d.dropna(subset=["ph.ecog"]).reset_index(drop=True)
    meal = elig["meal.cal"].to_numpy()
    missing = np.isnan(meal)
    # These design limits contain every possible original V1 anchor value.
    low, high = .8 * meal[~missing].min(), 1.2 * meal[~missing].max()
    fits = {p: [] for p in SHIFTS}
    counts = {p: [0, 0] for p in SHIFTS}
    for draw in imputed_meals(elig, reps=M, seed=SEED):
        for p in SHIFTS:
            shifted, nlo, nhi = shift_missing(draw, missing, p, low, high)
            np.testing.assert_array_equal(shifted[~missing], meal[~missing])
            fits[p].append(fit(elig, shifted))
            counts[p][0] += nlo
            counts[p][1] += nhi

    rows = []
    total = int(missing.sum()) * M
    for p in SHIFTS:
        q, se, crit, between = pool(fits[p])
        j = TERMS.index("Meal calories / 250 kcal")
        h, l, u = map(float, np.exp([q[j], q[j]-crit[j]*se[j], q[j]+crit[j]*se[j]]))
        nlo, nhi = counts[p]
        rows.append(dict(shift_pct=p, n=len(elig), events=int(elig.event.sum()),
                         imputations=M, missing_per_imputation=int(missing.sum()),
                         hr=h, lower=l, upper=u, log_se=float(se[j]),
                         between_variance_share=float(between[j]), lower_cap_count=nlo,
                         upper_cap_count=nhi, draw_values=total, cap_fraction=(nlo+nhi)/total,
                         ci_includes_one=bool(l <= 1 <= u)))

    base = json.loads(Path(baseline_path).read_text())
    assert base["source"]["sha256"] == SHA and base["imputations"] == M and base["seed"] == SEED
    anchors = {}
    for p, name in ANCHORS.items():
        old, = [r for r in base["models"] if r["method"] == name and r["term"] == TERMS[-1]]
        new, = [r for r in rows if r["shift_pct"] == p]
        keys = ("hr", "lower", "upper", "log_se", "between_variance_share")
        err = max(abs(new[k] - old[k]) for k in keys)
        if err > TOL or (new["n"], new["events"]) != (old["n"], old["events"]) or new["cap_fraction"] != 0:
            raise ValueError(f"Baseline regression check failed at {p}%")
        anchors[str(p)] = {"v1_method": name, "max_abs_difference": err}

    meta = dict(version="1.1.0", source_sha256=SHA, shift_pct=list(SHIFTS), seed=SEED,
                imputations=M, eligible=len(elig), events=int(elig.event.sum()),
                excluded_ecog=len(d)-len(elig), missing_meal=int(missing.sum()),
                observed_min=float(meal[~missing].min()), observed_max=float(meal[~missing].max()),
                limit_low=float(low), limit_high=float(high), anchor_tolerance=TOL,
                anchor_checks=anchors, scenarios=rows)
    target = Path(target)
    target.mkdir(exist_ok=True, parents=True)
    (target/"sensitivity.json").write_text(json.dumps(meta, indent=2, allow_nan=False)+"\n")
    with (target/"sensitivity.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return meta


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache", type=Path, default=ROOT/".cache"/"cancer.rda")
    cli.add_argument("--output", type=Path, default=ROOT/"outputs")
    args = cli.parse_args()
    report = run(args.cache, args.output, ROOT/"outputs"/"results.json")
    for r in report["scenarios"]:
        print("{shift_pct:+d}%  HR {hr:.5f} ({lower:.5f}, {upper:.5f}); capped {lower_cap_count}+{upper_cap_count}/{draw_values}".format(**r))
    print("Bounds:", report["limit_low"], report["limit_high"], "Anchor checks:", report["anchor_checks"])
