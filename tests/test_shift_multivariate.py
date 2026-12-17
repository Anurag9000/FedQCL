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
    def test_full_coordinates_and_fit_horizon(self):
        from dataclasses import replace
        a=Report(0,0,0,tuple(range(65)),(4.,*([0.]*64)),kind="tier_a_gradients",metric="tier_a",space=make_layout([("task_0","current",64,"relative")],"test"),sample_count=4)
        z=np.zeros(64);z[1]=1.
        b=replace(a,counts=(4.,*z))
        self.assertEqual(np.count_nonzero(vector(b,a,"signed","legacy8")),0)
        self.assertEqual(np.count_nonzero(vector(b,a,"signed","full")),1)
        state={}
        for r in range(5):self.assertIsNone(step(state,np.full(64,.1),r,0,"mewma","signed",5))
        self.assertGreater(step(state,np.full(64,.9),5,0,"mewma","signed",5),0.)
        self.assertLessEqual(state["empirical_rank"],4)
        self.assertEqual(len(state["whiten_basis"]),5)

    def test_typed_native_view_eligibility(self):
        from flcore.sync.shift_multivariate import supports_multivariate
        for kind,op in (("tier_a_ext_copula","copula_mmd"),("tier_a_ext_class_adjusted_covariance","bures"),("tier_a_ext_regional_channel_covariance","bures")):
            self.assertTrue(supports_multivariate(kind,op))
            self.assertFalse(supports_multivariate(kind,"default"))
        self.assertTrue(supports_multivariate("tier_a_ext_relu_hurdle","hellinger_kantorovich"))
        self.assertTrue(supports_multivariate("tier_a_ext_relu_hurdle","hurdle_quantile_w1"))
        self.assertTrue(supports_multivariate("tier_a_ext_uniform_target_gradient","angular"))
        self.assertTrue(supports_multivariate("tier_a_ext_uniform_target_gradient","standardized_rms"))

    def test_submass_retains_zero_atom(self):
        from dataclasses import replace
        from flcore.sync.comparators import wrap
        from types import SimpleNamespace
        a=Report(0,0,0,tuple(range(9)),(4.,*([0.]*8)),kind="tier_a_ext_relu_hurdle",metric="tier_a",space=make_layout([("task_0","current",8,"comparison_submass")],"test"),sample_count=4)
        a=wrap(a,None,SimpleNamespace(sync_comparison="hellinger_kantorovich",sync_comparison_view="native"))
        b=replace(a,counts=(4.,.5,*([0.]*7)))
        np.testing.assert_allclose(vector(b,a,"signed"),[-.5,.5,*([0.]*7)])

    def test_vector_reference_does_not_run_scalar_comparator(self):
        from unittest.mock import patch
        state={}
        with patch("flcore.sync.shift_references.distance",side_effect=AssertionError("unused scalar comparator")):
            for r in range(5):
                v,_=observe(state,report(r,(1.,2.,3.)),r,.1,"mewma")
                d=state["multivariate_diagnostic"]
                self.assertEqual(d["effective_history"],max(0,r-3))
                self.assertEqual(d["fit_count"],min(r,3))
            self.assertEqual(v,0.)
            self.assertTrue(d["informative"])
            self.assertEqual(d["observed_streak"],4)
            observe(state,None,5,.1,"mewma")
            self.assertEqual(state["multivariate_diagnostic"]["reset"],"missing")

    def test_support_aware_projection_keeps_explicit_missingness(self):
        from dataclasses import replace
        a=Report(0,0,0,tuple(range(4)),(4.,.1,0.,0.),kind="tier_a_ext_composition_conditional_loss",metric="tier_a",space=make_layout([("task_0:first","current",1,"relative"),("task_0:second","current",1,"relative")],"test"),sample_count=4)
        b=replace(a,round=1,counts=(0.,0.,4.,.5))
        self.assertIsNone(vector(b,a,"signed","full"))
        np.testing.assert_allclose(vector(b,a,"signed","support_aware"),[-1.,0.,1.])
        np.testing.assert_allclose(vector(a,a,"signed","support_aware"),[0.,0.,0.])
        c=replace(a,round=2,counts=(4.,.1,4.,.7))
        np.testing.assert_allclose(vector(c,a,"signed","support_aware"),[0.,0.,1.])

    def test_reference(self):
        a=report(0,(0.,1.,2.));b=report(1,(1.,1.,2.))
        self.assertTrue(np.allclose(vector(a,a),0.))
        self.assertGreater(vector(a,b)[0],0.)
        self.assertIsNone(vector(a,report(1,(1.,2.,3.),1)))
        state={}
        for r in range(5):
            v,ref=observe(state,report(r,(1.,2.,3.)),r,.1,"mewma")
        self.assertAlmostEqual(v,0.);self.assertEqual(ref,state["fixed"].id)
