import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.shift_multivariate import step,vector,observe,MODES
from flcore.sync.policies import Report
from flcore.sync.tier_a_reports import make_layout
def report(r,v,task=0):
    return Report(0,task,r,(0,1,2,3),(4.,*v),kind="tier_a_ext_composition_conditional_loss",metric="tier_a",space=make_layout([("task_0","current",3,"relative")],"test"),sample_count=4)
class Multivariate(unittest.TestCase):
    def test_shift(self):
        for mode in MODES[1:]:
            state={}
            vals=[step(state,[.1,.1],i,0,mode) for i in range(5)]
            self.assertIsNone(vals[0]);self.assertAlmostEqual(vals[-1],0.)
            out=step(state,[.8,.8],5,0,mode)
            if mode=="graph_scan":self.assertGreaterEqual(out,0.)
            else:self.assertGreater(out,0.,mode)
            self.assertIsNone(step(state,None,6,0,mode))
            self.assertFalse(state)
    def test_graph_separation(self):
        state={}
        for i,x in enumerate([.10,.11,.12,.80,.81,.82]):
            out=step(state,[x,x],i,0,"graph_scan")
        self.assertGreater(out,0.)
    def test_reference(self):
        a=report(0,(0.,1.,2.));b=report(1,(1.,1.,2.))
        self.assertTrue(np.allclose(vector(a,a),0.))
        self.assertGreater(vector(a,b)[0],0.)
        self.assertIsNone(vector(a,report(1,(1.,2.,3.),1)))
        state={}
        for r in range(5):
            v,ref=observe(state,report(r,(1.,2.,3.)),r,.1,"mewma")
        self.assertAlmostEqual(v,0.);self.assertEqual(ref,state["fixed"].id)
