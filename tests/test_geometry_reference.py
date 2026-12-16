import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.geometry_reference import matrix_center,weighted_median,probability_center,geometric_center,simplex_center
from flcore.sync.policies import Report,distance
from flcore.sync.tier_a_reports import make_layout
from flcore.sync.comparators import wrap
from types import SimpleNamespace
from dataclasses import replace

class GeometryReference(unittest.TestCase):
    def test_scalar_centers(self):
        a=np.array([[[1.]],[[9.]]]);w=[.5,.5]
        self.assertAlmostEqual(matrix_center(a,w,"bures")[0,0],4.,places=4)
        for op in ("log_euclidean","affine_invariant"):
            self.assertAlmostEqual(matrix_center(a,w,op)[0,0],3.,places=4)
        np.testing.assert_allclose(weighted_median([[0,1,2],[2,3,4]],[.2,.8]),[2,3,4])
        np.testing.assert_allclose(probability_center([[.9,.1],[.1,.9]],[.5,.5]),[.5,.5])
    def test_probability_geometries(self):
        p=np.array([[1.,0.,0.],[0.,1.,0.]])
        np.testing.assert_allclose(simplex_center(p,[.5,.5],"js"),[.5,.5,0.],atol=1e-7)
        np.testing.assert_allclose(simplex_center(p,[.75,.25],"hellinger"),[.9,.1,0.],atol=1e-7)
        np.testing.assert_allclose(simplex_center(p,[.75,.25],"tv"),[1.,0.,0.],atol=1e-7)
    def test_finite_transport_centers(self):
        from flcore.sync.geometry_reference import transport_lp_center,hk_center,sinkhorn_center
        p=np.array([[1.,0.],[0.,1.]])
        np.testing.assert_allclose(transport_lp_center(p,[.75,.25],np.array([[0.,1.],[1.,0.]])),[1.,0.],atol=1e-7)
        np.testing.assert_allclose(transport_lp_center(p,[.75,.25],np.array([[0.,1.],[1.,0.]]),unbalanced=True),[1.,0.],atol=1e-7)
        a=np.zeros((2,8));a[:,2]=[.25,1.]
        q=hk_center(a,[.5,.5]);self.assertAlmostEqual(q[2],.5625,places=4)
        q=sinkhorn_center(p,[.5,.5],np.array([[0.,1.],[1.,0.]]),1.)
        np.testing.assert_allclose(q,[.5,.5],atol=1e-7)
        a=np.array([[[1.]],[[9.]]])
        for op in ("directed_logdet","von_neumann"):
            self.assertAlmostEqual(matrix_center(a,[.5,.5],op)[0,0],5.)
    def test_covmom_reconstruction(self):
        a=Report(0,0,0,(0,1,2),(2.,1.,2.),kind="tier_a_ext_joint_observables",space=make_layout([("cov","current",2,"covmom")],"fixed"),metric="tier_a",sample_count=2)
        a=wrap(a,None,SimpleNamespace(sync_comparison="bures",sync_comparison_view="native"))
        b=replace(a,client=1,counts=(2.,3.,18.))
        q=geometric_center([a,b],a)
        self.assertTrue(q.valid());self.assertAlmostEqual(q.counts[1],2.)
        self.assertAlmostEqual(q.counts[2]-4.,4.,places=4)
if __name__=="__main__":unittest.main()
