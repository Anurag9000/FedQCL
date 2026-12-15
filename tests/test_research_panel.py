import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from research_panel import agreement,repeatability,balanced_variance,panel
class Panel(unittest.TestCase):
    def test_agreement(self):
        a=np.arange(5,dtype=float)
        self.assertAlmostEqual(agreement(a,a+2)["bias"],-2)
        self.assertAlmostEqual(repeatability(np.stack((a,a),axis=1))["icc_absolute_single"],1.)
        self.assertLess(repeatability(np.stack((a,a+10),axis=1))["icc_absolute_single"],1.)
    def test_variance(self):
        a=np.arange(4.)[:,None]+2*np.arange(3.)[None,:]
        r=balanced_variance(a,["method","seed"])
        self.assertAlmostEqual(r["effects"]["method×seed"]["sum_squares"],0.)
        self.assertAlmostEqual(sum(x["fraction"] for x in r["effects"].values()),1.)
    def test_prediction(self):
        rng=np.random.default_rng(3);rows=[]
        for i in range(30):
            x,z=rng.normal(size=2)
            rows.append(dict(run_id=str(i),group=str(i),source_sha256="a"*64,feature_round=10,target_round=49,
                target_split="validation",split="fit" if i<20 else "test",setting="S14" if i%2 else "S04",values=[x,z],target=4*x))
        spec={"features":["x","noise"],"feature_costs":[1,2],"relative_rmse_tolerance":.2,"rows":rows}
        result=panel(spec)
        self.assertLess(result["full_heldout_rmse"],result["intercept_heldout_rmse"])
        self.assertGreater(result["conditional_leave_one_out_rmse_increase"]["x"],0.)
        self.assertIn("x",result["selected_features"])
        rows[-1]["group"]="0"
        with self.assertRaises(ValueError):panel(spec)
if __name__=="__main__":unittest.main()
