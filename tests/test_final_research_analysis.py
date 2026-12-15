import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from final_research_analysis import confidence_sequence,max_statistic,detection_survival,fpca,grouped_regression
class FinalAnalysis(unittest.TestCase):
    def test_confidence_sequence(self):
        a=np.full((2,100),.5);lo,hi=confidence_sequence(a)
        self.assertTrue((lo<=.5).all() and (hi>=.5).all())
        self.assertLess(float(hi[0,-1]-lo[0,-1]),1.)
    def test_maxT(self):
        rng=np.random.default_rng(3);x=rng.normal(0,.1,(8,8));x[:,1]+=5
        q=max_statistic(x)
        self.assertEqual(q["permutations"],256);self.assertLessEqual(q["adjusted_p"][1],.05)
        self.assertTrue(q["hierarchy"][0]["children"][1]["localized"])
    def test_survival(self):
        q=detection_survival([[1,0,0],[0,1,0],[0,0,0]])
        self.assertEqual(q["curve"][-1]["censored"],1);self.assertAlmostEqual(q["curve"][-1]["survival"],1/3)
        self.assertEqual(q["median_delay"],2)
    def test_fpca(self):
        q=fpca([[1,2,3],[2,3,4],[3,4,5]])
        self.assertAlmostEqual(q["explained_fraction"][0],1.)
    def test_grouped(self):
        rows=[{"setting":s,"experiment":s+str(e),"feature_order":["a","b"],"features":[float(x),float(x%2)],"utility":float(x)} for s in ("A","B","C") for e in range(3) for x in range(4)]
        q=grouped_regression(rows);self.assertEqual(len(q),3);self.assertTrue(all(x["test_trajectories"]==3 for x in q))
if __name__=="__main__":unittest.main()
