import unittest
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from analyze import life_table,at,median_day,pool,apparent_c,ROOT,METHODS,TERMS,cohort
from types import SimpleNamespace
import numpy as np
from tempfile import NamedTemporaryFile

class StatisticalContract(unittest.TestCase):
    def test_tied_death_censor(self):
        l=life_table([1,1,2,3],[1,0,1,0])
        self.assertEqual(l.risk.tolist(),[4,2,1]);self.assertEqual(l.censored.tolist(),[1,0,1])
        self.assertAlmostEqual(at(l,1)[0],.75);self.assertAlmostEqual(at(l,2)[0],.375)
        self.assertEqual(median_day(l),2);self.assertEqual(at(l,0),[1,1,1])
    def test_event_free(self):
        l=life_table([1,2],[0,0]);self.assertIsNone(median_day(l));self.assertEqual(at(l,1),[1.,1.,1.])
    def test_nonzero_between_imputation_variance(self):
        fits=[SimpleNamespace(params=np.array([q]),cov_params=lambda:np.array([[1.]])) for q in [.8,1.2]]
        m,se,z,frac=pool(fits)
        self.assertAlmostEqual(m[0],1.);self.assertAlmostEqual(se[0]**2,1.12);self.assertGreater(z[0],1.96)
    def test_concordance_orientation(self):
        self.assertEqual(apparent_c([1,2,3],[1,1,0],np.array([3,2,1])),1.)
        self.assertEqual(apparent_c([1,2,3],[1,1,0],np.ones(3)),.5)
    def test_source_hash_guard(self):
        with NamedTemporaryFile() as f:
            f.write(b"wrong");f.flush()
            with self.assertRaises(ValueError):cohort(f.name)
    def test_published_results(self):
        r=json.loads((ROOT/"outputs/results.json").read_text());g=r["groups"]["Full cohort"]
        self.assertEqual((g["n"],g["events"],g["censored"]),(228,165,63))
        self.assertEqual((g["median_days"],g["median_followup_reverse_km_days"]),(310,588))
        self.assertAlmostEqual(g["landmarks"][4]["survival"],.40924162446,places=8)
        self.assertEqual(g["landmarks"][4]["at_risk"],65)
        self.assertEqual(r["eligibility"]["complete"]+r["eligibility"]["imputed_meal"],r["eligibility"]["eligible"])
        self.assertEqual(r["eligibility"]["eligible"]+r["eligibility"]["excluded_ecog"],g["n"])
        self.assertEqual(len(r["models"]),len(METHODS)*len(TERMS))
        self.assertTrue(all(x["lower"]<=x["hr"]<=x["upper"] for x in r["models"]))
        self.assertEqual(r["diagnostics"]["early_events"]+r["diagnostics"]["late_events"],133)
    def test_asset_contract(self):
        studio=(ROOT/"docs/studio.html").read_text()
        self.assertTrue(all(needle in studio for needle in ['id="group"','id="method"','id="day"']))
        self.assertNotIn("@@JSON@@",studio);self.assertNotIn("<script src=",studio)
if __name__=="__main__":unittest.main()
