import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from shift_benchmark import stream,traces,evaluate,alarm_threshold,permutation,examples,NULLS,ALTERNATIVES,scores
class ShiftBenchmark(unittest.TestCase):
    def test_all_laws(self):
        for scenario in (*NULLS,*ALTERNATIVES):
            data=stream(np.random.default_rng(7),scenario)
            a=traces(*data)
            self.assertEqual(a.shape,(20,11))
            self.assertTrue(np.isfinite(a).all(),scenario)
    def test_null_threshold(self):
        a=np.arange(100.).reshape(20,5)
        self.assertEqual(alarm_threshold(a),99.)
        self.assertEqual(evaluate(a,99.)["alarm_rate"],0.)
        self.assertIsNone(alarm_threshold(a[:3]))
    def test_examples(self):
        self.assertEqual(examples()["parity_tv"],.5)
        a=np.random.default_rng(4).normal(size=(24,4))
        v=permutation("mmd_u",a,a+2,np.random.default_rng(9),19)
        self.assertTrue(0<v["p"]<=1)
    def test_scalar_screening_horizon(self):
        from shift_benchmark import screening_scalar_panel
        panel=screening_scalar_panel(17,20)
        self.assertEqual(panel["horizon"],10)
        lookup={(v["method"],v["calibration"]):v for v in panel["methods"]}
        self.assertNotIn(("adwin","fixed"),lookup)
        self.assertNotIn(("instant","warmup"),lookup)
        self.assertIn(("ewma","fixed"),lookup)
        self.assertIn(("ewma","warmup"),lookup)
        for row in panel["methods"]:
            self.assertEqual(row["calibration_paths_with_score"],20)
            self.assertIsNotNone(row["threshold"])
            self.assertLessEqual(row["results"]["iid"]["informative_fraction"],.9)
        a=lookup["ewma","warmup"]["results"]
        self.assertLess(a["missing"]["informative_fraction"],a["iid"]["informative_fraction"])
        self.assertLess(a["reference_reset"]["informative_fraction"],a["iid"]["informative_fraction"])

    def test_fusion(self):
        x=np.random.default_rng(7).random((4,6,11))
        for m in ("mean","max","topk","robust","whitened"):
            z=scores(x,x,m);self.assertEqual(z.shape,(4,6))
            self.assertTrue(np.all((z>=0)&(z<=1)))
if __name__=="__main__":unittest.main()
