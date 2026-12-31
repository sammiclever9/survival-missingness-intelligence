"""Regression checks use aggregate fixtures and synthetic examples, never publish rows."""
import csv
import json
from pathlib import Path
import re
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sensitivity import ANCHORS, M, SEED, SHA, SHIFTS, TOL, shift_missing


class SensitivityContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads((ROOT/"outputs/sensitivity.json").read_text())
        cls.rows = cls.meta["scenarios"]

    def test_observed_values_immutable_and_both_limits(self):
        # Synthetic data include observed values beyond either cap on purpose.
        orig = np.array([10., 50., 200., 2000.])
        mask = np.array([False, True, True, False])
        low, count_low, count_high = shift_missing(orig, mask, -60, 40., 230.)
        self.assertEqual((count_low, count_high), (1, 0))
        np.testing.assert_array_equal(low, [10., 40., 80., 2000.])
        high, count_low, count_high = shift_missing(orig, mask, 60, 40., 230.)
        self.assertEqual((count_low, count_high), (0, 1))
        np.testing.assert_array_equal(high, [10., 80., 230., 2000.])
        np.testing.assert_array_equal(orig, [10., 50., 200., 2000.])
        with self.assertRaises(ValueError):shift_missing(orig, mask, 90, 40., 230.)

    def test_denominators_grid_and_clipping(self):
        self.assertEqual(self.meta["source_sha256"], SHA)
        self.assertEqual((self.meta["seed"], self.meta["imputations"]), (SEED, M))
        self.assertEqual([r["shift_pct"] for r in self.rows], list(SHIFTS))
        self.assertEqual((self.meta["eligible"], self.meta["events"], self.meta["missing_meal"], self.meta["excluded_ecog"]), (227,164,47,1))
        self.assertAlmostEqual(self.meta["limit_low"], .8*self.meta["observed_min"])
        self.assertAlmostEqual(self.meta["limit_high"], 1.2*self.meta["observed_max"])
        for r in self.rows:
            self.assertEqual((r["n"], r["events"], r["imputations"], r["missing_per_imputation"], r["draw_values"]), (227,164,40,47,1880))
            self.assertTrue(r["lower"] < r["hr"] < r["upper"])
            self.assertEqual(r["ci_includes_one"], r["lower"]<=1<=r["upper"])
            self.assertTrue(0 <= r["between_variance_share"] < 1)
            self.assertEqual(r["cap_fraction"], (r["lower_cap_count"]+r["upper_cap_count"])/1880)

    def test_numeric_anchor_parity(self):
        old = json.loads((ROOT/"outputs/results.json").read_text())
        for p, method in ANCHORS.items():
            r, = [s for s in self.rows if s["shift_pct"] == p]
            v1, = [m for m in old["models"] if m["method"]==method and m["term"]=="Meal calories / 250 kcal"]
            for key in ("hr","lower","upper","log_se","between_variance_share"):
                self.assertAlmostEqual(r[key],v1[key],delta=TOL)
            self.assertEqual(r["cap_fraction"],0)

    def test_claims_and_csv(self):
        self.assertTrue(all(r["ci_includes_one"] for r in self.rows))
        self.assertEqual([r["shift_pct"] for r in self.rows if r["hr"] > 1], [-60])
        self.assertEqual(min(self.rows,key=lambda r:r["hr"])["shift_pct"], 50)
        self.assertEqual(max(r["lower_cap_count"]+r["upper_cap_count"] for r in self.rows),64)
        with (ROOT/"outputs/sensitivity.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows),len(self.rows))
        for a,b in zip(rows,self.rows):
            for k in b:
                self.assertEqual(a[k],str(b[k]))

    def test_explorer_matches_aggregate_and_offline_links(self):
        h=(ROOT/"docs/sensitivity.html").read_text()
        self.assertNotIn("@@",h);self.assertNotIn("<script src=",h)
        self.assertEqual(json.loads(re.search(r'id="data">(.*?)</script>',h).group(1)), self.rows)
        self.assertEqual(h.count('<tr data-pct='),13)
        for file in ("index.html","studio.html"):
            self.assertIn('href="sensitivity.html"',(ROOT/"docs"/file).read_text())
        self.assertIn('href="index.html"',h)
        self.assertIn('href="studio.html"',h)

if __name__=="__main__":unittest.main()
