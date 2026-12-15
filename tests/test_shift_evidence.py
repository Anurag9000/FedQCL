import sys,unittest,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from shift_evidence import path_threshold,alpha_spending,conformal_martingale,synthetic
from shift_alarm_campaign import ids,CAL_SEEDS,TEST_SEEDS
class Evidence(unittest.TestCase):
    def test_threshold_and_spending(self):
        x=np.arange(100.).reshape(20,5)
        self.assertEqual(path_threshold(x),99.)
        self.assertIsNone(path_threshold(x[:3]))
        a=alpha_spending(x,x+1000)
        self.assertFalse(a["eligible"]);self.assertFalse(a["alarms"].any())
    def test_martingale(self):
        x=np.random.default_rng(3).integers(0,4,(100,20))
        self.assertTrue(np.isfinite(conformal_martingale(x)).all())
        v=synthetic()
        self.assertLess(v["methods"]["iid_null"]["conformal_power_mixture"]["alarm_fraction"],.09)
        self.assertLess(v["methods"]["iid_null"]["whole_path_max"]["alarm_fraction"],.10)
    def test_ledger(self):
        from campaign_matrix import build
        self.assertFalse(set(CAL_SEEDS)&set(TEST_SEEDS))
        self.assertEqual(len(ids()),160)
        with tempfile.TemporaryDirectory() as d:
            jobs=build(Path(d)/"ledger.jsonl",comparison_axis=True,comparison_screen=True,shift_domain_screen="alarms")
            self.assertEqual({j["semantic_id"] for j in jobs if j["kind"]=="train"},ids())
            self.assertEqual(len(jobs),323)
