import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.shift_references import update,MODES
from flcore.sync.sequential import extra_step,EXTRA_MODES,update_scores
from flcore.sync.policies import Report
from flcore.sync.tier_a_reports import make_layout

def report(r,value,task=0):
    return Report(0,task,r,(0,1,2),(4.,value,1-value),kind="tier_a_distributions",metric="tier_a",space=make_layout([("x","current",2,"tv")],"fixed"),sample_count=4)
class ShiftPolicies(unittest.TestCase):
    def test_references(self):
        for mode in MODES[1:]:
            state={}
            self.assertIsNone(update(state,report(0,.1),0,mode)[0])
            for r in range(1,8):
                score,ref=update(state,report(r,.1+r*.1),r,mode)
                self.assertTrue(score is None or 0<=score<=1,mode)
            self.assertIsNone(update(state,report(8,.5,1),8,mode)[0])
        fixed={};dual={}
        for r in range(4):
            a=update(fixed,report(r,r*.1),r,"fixed")[0]
            b=update(dual,report(r,r*.1),r,"dual")[0]
        self.assertAlmostEqual(a,.3);self.assertAlmostEqual(b,.3)
    def test_common_drift(self):
        from dataclasses import replace
        from flcore.sync.shift_peer import observe,choose
        state={};ids=(0,1,2)
        a={i:replace(report(0,.2),client=i) for i in ids}
        observe(state,ids,a,0,.1)
        b={i:replace(report(1,.8),client=i) for i in ids}
        scores,refs,d=observe(state,ids,b,1,.1)
        self.assertAlmostEqual(d["global_centroid_distance"],.6)
        self.assertAlmostEqual(d["relative_component_rms"],0.)
        self.assertGreater(d["common_component_rms"],0.)
        for mode in ("absolute","absolute_relative","global_weighted"):
            self.assertEqual(choose(ids,{},(),b,scores,d,.1,1,mode),(0,))
    def test_detectors(self):
        for mode in EXTRA_MODES:
            state={}
            for r,x in enumerate([.1]*8+[.8]*8):
                v=update_scores(state,{0:x},{0:"same"},r,0,"own",mode)[0]
                self.assertTrue(v is None or 0<=v<=1,mode)
            self.assertIsNone(update_scores(state,{0:None},{0:"same"},16,0,"own",mode)[0])
            self.assertFalse(state)
if __name__=="__main__":unittest.main()
