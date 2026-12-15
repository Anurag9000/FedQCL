import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.sequential import conformal_step,update_scores

class RankPower(unittest.TestCase):
    def test_formula_and_reset(self):
        state,z=conformal_step(None,.5,.1,.5)
        import math
        e=sum(v*.5**(v-1) for v in (.25,.5,.75))/3
        self.assertAlmostEqual(z,e/(1+e))
        self.assertEqual(len(state["history"]),1)
        a={};b={}
        for r in range(6):
            x=update_scores(a,{0:r/10},{0:"a"},r,0,"own","conformal_power",random_seed=42)
            y=update_scores(b,{0:r/10},{0:"a"},r,0,"own","conformal_power",random_seed=42)
            self.assertEqual(x,y)
        self.assertEqual(a,b)
        update_scores(a,{0:.5},{0:"b"},6,0,"own","conformal_power",random_seed=42)
        self.assertEqual(len(a[0]["value"]["history"]),1)
        self.assertIsNone(update_scores(a,{0:None},{0:"b"},7,0,"own","conformal_power")[0])
        self.assertFalse(a)
    def test_fusion(self):
        try:import torch
        except ImportError:self.skipTest("torch unavailable")
        from flcore.sync.shift_fusion import combine
        fit=[[0.,0.,1.],[1.,1.,0.],[.5,.5,.5],[.75,.75,.75]]
        self.assertAlmostEqual(combine([.2,.2,.2],"redundancy",fit),.2)
        self.assertLess(combine([0.,0.,0.],"rank_mean",fit),combine([1.,1.,1.],"rank_mean",fit))
        self.assertTrue(0<=combine([.2,.8,.5],"redundancy",fit)<=1)
