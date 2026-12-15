import sys,unittest
from pathlib import Path
from itertools import combinations
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from research_outcome_analysis import attribution,brier_components,missing_bounds,survival,km
class Outcomes(unittest.TestCase):
    def test_attribution(self):
        ids=(0,1,2)
        v={frozenset(s):sum(i+1 for i in s)+(4 if 0 in s and 1 in s else 0) for k in range(4) for s in combinations(ids,k)}
        a=attribution(v,ids)
        self.assertEqual(a["shapley"],{0:3.,1:4.,2:3.})
        self.assertAlmostEqual(a["pair_interactions"]["0:1"],4.)
        self.assertAlmostEqual(a["pair_interactions"]["1:2"],0.)
        v.pop(frozenset())
        with self.assertRaises(ValueError):attribution(v,ids)
    def test_brier(self):
        p=np.array([[.9,.1],[.8,.2],[.2,.8],[.1,.9]])
        y=np.array([0,1,1,1])
        a=brier_components(p,y)
        self.assertAlmostEqual(a["grouped_brier"],a["reliability"]-a["resolution"]+a["uncertainty"])
        self.assertAlmostEqual(a["raw_brier"],np.mean(np.sum((p-np.eye(2)[y])**2,axis=1)))
    def test_missing(self):
        a=missing_bounds([.2,.6],4)
        self.assertAlmostEqual(a["lower_mean_bound"],.2)
        self.assertAlmostEqual(a["upper_mean_bound"],.7)
    def test_censor(self):
        v=survival({0:np.array([True,False]),1:np.array([True,False]),3:np.array([True,True])},0)
        self.assertEqual(v["sustained_two"],[(2,True),(2,False)])
        self.assertAlmostEqual(km(v["first_correct"])[-1]["survival"],.5)
if __name__=="__main__":unittest.main()
