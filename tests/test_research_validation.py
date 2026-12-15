import math,sys,unittest,json
from pathlib import Path
from dataclasses import asdict
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from research_validation import adjust,paired_inference,synthetic,confirm,betting_trace,quantile_reliability
from research_rate_distortion import coarsen,replay_round
from flcore.sync.tier_a_reports import make_layout
from flcore.sync.policies import Report,distance,central_peer_select,threshold_value

class Validation(unittest.TestCase):
    def test_multiplicity_and_paired(self):
        np.testing.assert_allclose(adjust([.01,.04,.03],"holm"),[.03,.06,.06])
        np.testing.assert_allclose(adjust([.01,.04,.03],"bh"),[.03,.04,.04])
        self.assertTrue(all(a>=b for a,b in zip(adjust([.01,.04,.03],"by"),adjust([.01,.04,.03],"bh"))))
        self.assertIsNone(paired_inference([.1]*5,.05)["equivalence_p"])
        self.assertLess(paired_inference([.01,.02,.03,.015,.025],.1)["noninferiority_p"],.05)
        with self.assertRaises(ValueError):paired_inference([.1]*3,.05)
        with self.assertRaises(ValueError):confirm({"hypotheses":[{"id":"x","margin":.1,"pairs":[{"group":"same","candidate":1,"reference":0}]*5}]})
    def test_synthetic_reliability(self):
        result=synthetic(90210)
        self.assertEqual(result["schema"],1)
        self.assertEqual(len(result["quantile_reliability"]),48)
        self.assertGreater(result["eprocess"]["persistent_shift"]["postchange_first_alarm_fraction"],result["eprocess"]["iid_null"]["alarm_fraction"])
        self.assertLess(result["eprocess"]["iid_null"]["alarm_fraction"],.06)
        self.assertLess(result["eprocess"]["dependent_null"]["alarm_fraction"],.06)
        json.dumps(result,allow_nan=False)
    def test_same_state_compression(self):
        rs={}
        for i in range(3):
            q=np.linspace(0.,1.,41)+i*.2
            layout=json.loads(make_layout([("x","current",41,"comparison_quantile_grid")],"fixed").split(":",1)[1])
            layout.update(comparison="quantile_w1",comparison_view="native")
            r=Report(i,0,1,tuple(range(42)),tuple([32.,*q]),kind="tier_a_ext_weight_distribution",
                     metric="tier_a",space="tier_a:"+json.dumps(layout,sort_keys=True,separators=(",",":")),sample_count=32)
            self.assertTrue(r.valid());rs[i]=r
        last={i:0 for i in rs};tau=threshold_value(.1)
        chosen=central_peer_select(tuple(rs),last,(),rs,tau,1)
        row={"round":1,"task":0,"available":list(rs),"selected":list(chosen),"sampled_reports":{i:asdict(r) for i,r in rs.items()}}
        result=replay_round(row,last,1,tau,4)
        self.assertEqual(len(result),3)
        for x in result:
            self.assertAlmostEqual(x["mean_abs_distance_error"],0.,places=10)
        self.assertLess(result[0]["payload_bytes"],result[-1]["payload_bytes"])
        self.assertEqual(result[-1]["slot_replacement_fraction"],0.)
if __name__=="__main__":unittest.main()
