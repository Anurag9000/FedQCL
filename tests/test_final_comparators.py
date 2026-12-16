import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.comparators import finite_mass_transport,native_distance
class FinalComparators(unittest.TestCase):
    def test_mass(self):
        a=np.zeros(8);b=a.copy();a[2]=.25;b[2]=1.
        self.assertAlmostEqual(finite_mass_transport(a,b,"hellinger_kantorovich"),.5,places=5)
        self.assertAlmostEqual(finite_mass_transport(a,b,"unbalanced_w1"),.75)
        self.assertAlmostEqual(finite_mass_transport(a,np.zeros(8),"hellinger_kantorovich"),.5)
        b[2]=0;b[3]=.25
        self.assertGreater(finite_mass_transport(a,b,"hellinger_kantorovich"),0)
        self.assertAlmostEqual(finite_mass_transport(a,b,"hellinger_kantorovich"),finite_mass_transport(b,a,"hellinger_kantorovich"),places=5)
    def test_procrustes(self):
        a=np.arange(12,dtype=float).reshape(4,3);b=a[:,::-1]
        self.assertLess(native_distance("orthogonal_procrustes","a","comparison_anchor_matrix",a.ravel(),b.ravel(),"tier_a_ext_anchor_procrustes_geometry"),1e-6)
    def test_sobolev(self):
        a=np.arange(6.);b=a+1
        self.assertAlmostEqual(native_distance("sobolev_path","a","comparison_path",a,b,"tier_a_ext_temporal_trajectory"),.5)
    def test_missing_not_maximal(self):
        from flcore.sync.policies import Report,distance
        from flcore.sync.tier_a_reports import make_layout
        from dataclasses import replace
        a=Report(0,0,0,tuple(range(4)),(4.,.2,0.,0.),kind="tier_a_ext_class_selectivity",metric="tier_a",space=make_layout([("observed","current",1,"relative"),("missing","current",1,"relative")],"test"),sample_count=4)
        b=replace(a,client=1,counts=(4.,.2,4.,.8))
        self.assertEqual(distance(a,b),0.)
        c=replace(a,client=2,counts=(0.,0.,4.,.8))
        self.assertIsNone(distance(a,c))
    def test_partial_support_contract_and_fusion_prefix(self):
        from flcore.sync.policies import Report,distance,nearest
        from flcore.sync.tier_a_reports import make_layout,support_summary
        from dataclasses import replace
        layout=[(f"task_0:fusion_{i}","current",1,"unit_l1" if i==0 else "optional_unit_l1") for i in range(3)]
        a=Report(0,0,0,tuple(range(6)),(4.,.2,4.,.3,4.,.8),kind="tier_a_ext_reference_normalized_fusion",metric="tier_a",space=make_layout(layout,"fixed"),sample_count=4)
        b=replace(a,client=1,counts=(4.,.9,4.,.4,0.,0.))
        c=replace(a,client=2,counts=(4.,.2,0.,0.,0.,0.))
        self.assertAlmostEqual(distance(a,b),.1)
        self.assertAlmostEqual(support_summary(a,b)["fraction"],2/3)
        self.assertIsNone(distance(a,c))
        self.assertEqual(support_summary(a,c)["common"],1)
        d=replace(a,client=3,counts=(4.,.1,4.,.1,4.,.4))
        self.assertEqual(nearest(0,(1,3),{0:a,1:b,3:d})[1],3)
        space=make_layout(layout,"fixed:fusion_compare=cheap")
        aa=replace(a,space=space);cc=replace(c,space=space)
        self.assertEqual(distance(aa,cc),0.)
        self.assertEqual(support_summary(aa,cc)["fraction"],1.)
        self.assertEqual(support_summary(aa,cc)["fusion_common_depth"],{"task_0":0})
    def test_optional_channels(self):
        from flcore.sync.policies import Report,distance
        from flcore.sync.tier_a_reports import make_layout
        from dataclasses import replace
        r=Report(0,0,0,tuple(range(4)),(4.,.2,0.,0.),kind="tier_a_ext_diagnostic_escalation",metric="tier_a",space=make_layout([("cheap","current",1,"unit_l1"),("extra","current",1,"optional_unit_l1")],"fixed"),sample_count=4)
        s=replace(r,client=1,counts=(4.,.3,4.,.9))
        self.assertTrue(r.valid() and s.valid())
        self.assertIsNone(distance(r,s))
        self.assertAlmostEqual(distance(r,replace(s,counts=(4.,.3,0.,0.))),.1)
        from flcore.sync.policies import pooled
        aggregate=pooled([r,s],r)
        self.assertEqual(aggregate.counts[2:],(0.,0.))
        self.assertIsNone(distance(s,aggregate))
    def test_structured_matrix_validation(self):
        from flcore.sync.tier_a_reports import valid_matrix
        self.assertTrue(valid_matrix((1.,.5,.5,1.),"comparison_psd"))
        self.assertFalse(valid_matrix((1.,2.,2.,1.),"comparison_psd"))
        self.assertFalse(valid_matrix((1.,0.,.5,1.),"comparison_psd"))
        self.assertFalse(valid_matrix((1.,.5),"covmom"))
        self.assertTrue(valid_matrix((0.,2.,2.,0.),"comparison_resistance"))
        self.assertFalse(valid_matrix((1.,2.,2.,0.),"comparison_resistance"))
        self.assertTrue(valid_matrix((.75,.25,.25,.75),"comparison_graph_diffusion"))
        self.assertFalse(valid_matrix((1.,1.,1.,1.),"comparison_graph_diffusion"))
    def test_rank_constant(self):
        a=np.ones(4)
        self.assertIsNone(native_distance("rank_spearman","a","relative",a,a,"tier_a_ext_class_selectivity"))
        self.assertIsNone(native_distance("rank_spearman","a","relative",a,np.arange(4),"tier_a_ext_class_selectivity"))
    def test_undefined_rank_support_and_partial_coverage(self):
        from flcore.sync.policies import Report,distance,coverage
        from flcore.sync.tier_a_reports import make_layout,support_summary
        from flcore.sync.comparators import wrap
        from types import SimpleNamespace
        from dataclasses import replace
        layout=[("flat","current",3,"relative"),("vary","current",3,"relative")]
        a=Report(0,0,0,tuple(range(8)),(4.,1.,1.,1.,4.,1.,2.,3.),kind="tier_a_ext_class_selectivity",metric="tier_a",space=make_layout(layout,"fixed"),sample_count=4)
        a=wrap(a,None,SimpleNamespace(sync_comparison="rank_spearman",sync_comparison_view="native"))
        b=replace(a,client=1)
        e=support_summary(a,b)
        self.assertEqual(e["observed_common"],2)
        self.assertEqual(e["common"],1)
        self.assertAlmostEqual(distance(a,b),0.)
        c=coverage((0,1),(1,),{0:a,1:b},.1)[0]
        self.assertTrue(c["observed_covered"]);self.assertFalse(c["covered"])
        self.assertEqual(c["support_fraction"],.5)
    def test_procrustes_pool(self):
        from flcore.sync.policies import Report,distance,pooled
        from flcore.sync.tier_a_reports import make_layout
        from flcore.sync.comparators import wrap
        from types import SimpleNamespace
        from dataclasses import replace
        a=np.arange(12,dtype=float).reshape(4,3);a-=a.mean(0)
        r=Report(0,0,0,tuple(range(13)),(4.,*a.ravel()),kind="tier_a_ext_anchor_procrustes_geometry",metric="tier_a",space=make_layout([("a","current",12,"comparison_anchor_matrix")],"fixed"),sample_count=4)
        r=wrap(r,None,SimpleNamespace(sync_comparison="orthogonal_procrustes",sync_comparison_view="native"))
        s=replace(r,client=1,counts=(8.,*(-a).ravel()))
        p=pooled([r,s],r)
        self.assertTrue(p.valid())
        self.assertLess(distance(r,p),1e-6)
if __name__=="__main__":unittest.main()
