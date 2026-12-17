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
    def test_default_geometry_and_projected_occupancy(self):
        from flcore.sync.geometry_reference import geometric_center,supports_geometry_index
        from flcore.sync.policies import Report
        from flcore.sync.tier_a_reports import make_layout
        from dataclasses import replace
        for i in (2,6,18,50,74,79,96,97,98,100,103,107,108,109,115,116,117,134,173,174,175,181,21):self.assertTrue(supports_geometry_index(i,"default"))
        p=(1.,0.,0.,0.,0.,0.,0.,1.)
        q=(0.,1.,0.,0.,0.,0.,1.,0.)
        a=Report(0,0,0,tuple(range(9)),(3.,*p),kind="tier_a_ext_support_coverage",space=make_layout([("task_0","current",8,"tv")],"fixed"),metric="tier_a",sample_count=3)
        b=replace(a,client=1,counts=(1.,*q))
        center=geometric_center([a,b],a)
        self.assertTrue(center.valid())
        np.testing.assert_allclose(center.counts[1:],p,atol=1e-7)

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
    def test_constrained_probability_centers(self):
        from flcore.sync.geometry_reference import transport_reference
        a=Report(0,0,0,tuple(range(5)),(2.,1.,0.,1.,0.),kind="tier_a_functional",space=make_layout([("task_0","current",4,"js")],"fixed"),metric="tier_a",sample_count=2)
        for op in ("reverse_kl","tv","hellinger"):
            v=wrap(a,None,SimpleNamespace(sync_comparison=op,sync_comparison_view="native"))
            b=replace(v,client=1,counts=(2.,1.,0.,0.,1.))
            q=geometric_center([v,b],v)
            np.testing.assert_allclose(np.array(q.counts[1:]).reshape(2,2).sum(1),1.)
        x=np.zeros((2,128));x[:,0]=.5;x[0,64]=.5;x[1,65]=.5
        for op in ("glcm_w1","glcm_w2"):
            np.testing.assert_allclose(transport_reference(x,[.75,.25],op,"tv").reshape(2,64).sum(1),.5)
        a=Report(0,0,0,tuple(range(129)),(4.,*x[0]),kind="tier_a_ext_graylevel_cooccurrence",space=make_layout([("task_0","current",128,"tv")],"fixed"),metric="tier_a",sample_count=4)
        for op in ("reverse_kl","js","hellinger"):
            v=wrap(a,None,SimpleNamespace(sync_comparison=op,sync_comparison_view="native"))
            b=replace(v,client=1,counts=(4.,*x[1]))
            q=geometric_center([v,b],v)
            np.testing.assert_allclose(np.array(q.counts[1:]).reshape(2,64).sum(1),.5)
    def test_sparse_hamming_reference(self):
        from flcore.sync.geometry_reference import hamming_center
        for bits in (6,8):
            p=np.eye(2**bits)[[0,1,2**bits-1]]
            q=hamming_center(p,[.2,.6,.2])
            np.testing.assert_allclose(q,p[1],atol=1e-8)

    def test_reference_objective_descent(self):
        from flcore.sync.geometry_reference import sinkhorn_center,hk_center
        from flcore.sync.comparators import sinkhorn_cost,finite_mass_transport,matrix_distance,RIDGE
        p=np.array([[.8,.15,.05],[.05,.25,.7],[.2,.7,.1]])
        w=np.array([.2,.3,.5]);z=np.arange(3.);C=(z[:,None]-z[None,:])**2
        center=sinkhorn_center(p,w,C,1.)
        def loss(q):
            return sum(a*(sinkhorn_cost(x,q,C)-.5*(sinkhorn_cost(x,x,C)+sinkhorn_cost(q,q,C))) for a,x in zip(w,p))
        self.assertLessEqual(loss(center),loss(w@p)+1e-8)
        self.assertAlmostEqual(center.sum(),1.)
        h=np.zeros((3,8));h[0,2]=.25;h[1,3]=.7;h[2,2]=.4
        q=hk_center(h,w)
        hk=lambda z:sum(a*finite_mass_transport(x,z,"hellinger_kantorovich")**2 for a,x in zip(w,h))
        self.assertLessEqual(hk(q),hk(w@h)+3e-5)
        self.assertLessEqual(q.sum(),1.+1e-8)
        A=np.array([[[1.,.4],[.4,3.]],[[4.,-.3],[-.3,1.]],[[2.,.7],[.7,2.]]])
        shrink=lambda x:.8*x+(.2*np.trace(x)/2+RIDGE)*np.eye(2)
        def bures_loss(q):
            d=[matrix_distance("bures",np.zeros(2),shrink(x),np.zeros(2),shrink(q)) for x in A]
            return sum(a*(v/(1-v))**2 for a,v in zip(w,d))
        q=matrix_center(A,w,"shrinkage_bures")
        self.assertLessEqual(bures_loss(q),bures_loss(np.einsum("i,ijk->jk",w,A))+1e-8)
        self.assertGreaterEqual(np.linalg.eigvalsh(q).min(),-1e-9)
    def test_all_registered_reference_views(self):
        from flcore.sync.comparison_registry import native_operators,compatible_block,ORIGINAL_KINDS
        from flcore.sync.expanded_registry import ALL_KINDS
        from flcore.sync.geometry_reference import supports_geometry_index
        from test_all_native_distances import fixtures
        for i,kind in enumerate((*ORIGINAL_KINDS,*ALL_KINDS),1):
            for op in native_operators(i):
                if not supports_geometry_index(i,op):continue
                with self.subTest(family=i,operator=op):
                    seen=False
                    for metric,x,y in fixtures(i,op):
                        if not compatible_block(op,metric,kind):continue
                        x=np.asarray(x,float);y=np.asarray(y,float);support=4
                        if kind=="tier_a_functional":
                            support=2
                            x=(x.reshape(2,-1)/x.reshape(2,-1).sum(1,keepdims=True)).ravel()
                            y=(y.reshape(2,-1)/y.reshape(2,-1).sum(1,keepdims=True)).ravel()
                        if kind=="tier_a_ext_graylevel_cooccurrence":
                            x=(.5*x.reshape(2,64)/x.reshape(2,64).sum(1,keepdims=True)).ravel()
                            y=(.5*y.reshape(2,64)/y.reshape(2,64).sum(1,keepdims=True)).ravel()
                        a=Report(0,0,0,tuple(range(len(x)+1)),(float(support),*x),kind=kind,space=make_layout([("task_0","current",len(x),metric)],"fixed"),metric="tier_a",sample_count=support)
                        a=wrap(a,None,SimpleNamespace(sync_comparison=op,sync_comparison_view="native"))
                        if a is None or not a.valid():continue
                        b=replace(a,client=1,counts=(float(support),*y))
                        if not b.valid():continue
                        q=geometric_center([a,b],a)
                        self.assertTrue(q.valid())
                        for r in (a,b):
                            v=distance(r,q);self.assertIsNotNone(v);self.assertTrue(np.isfinite(v) and 0<=v<=1)
                        seen=True;break
                    self.assertTrue(seen,"no compatible reference fixture exercised")
    def test_hk_sparse_boundary_and_symmetry(self):
        from flcore.sync.comparators import finite_mass_transport
        from flcore.sync.geometry_reference import hk_center
        p=np.zeros(8);p[2]=.25
        q=np.zeros(8);q[3]=.7;q[7]=1e-10
        d=finite_mass_transport(p,q,"hellinger_kantorovich")
        self.assertAlmostEqual(d,finite_mass_transport(q,p,"hellinger_kantorovich"),places=4)
        self.assertAlmostEqual(finite_mass_transport(p,np.zeros(8),"hellinger_kantorovich"),.5)
        with self.assertRaises(ValueError):finite_mass_transport(p,-q,"hellinger_kantorovich")
        center=hk_center([p,q],[.4,.6])
        self.assertTrue(np.isfinite(center).all())
        self.assertLessEqual(center.sum(),1.+1e-8)

    def test_structured_report_validation(self):
        def report(kind,metric,values,support=2):
            n=len(values)
            return Report(0,0,0,tuple(range(n+1)),(float(support),*values),kind=kind,
                space=make_layout([("task_0","current",n,metric)],"fixed"),metric="tier_a",sample_count=support)
        self.assertFalse(report("tier_a_functional","js",[.8,.7,.2,.3]).valid())
        self.assertTrue(report("tier_a_functional","js",[.8,.2,.2,.8]).valid())
        self.assertFalse(report("tier_a_features","moments",[2.,1.]).valid())
        self.assertFalse(report("tier_a_ext_sliced_wasserstein","comparison_quantiles",[2.,1.,0.,3.,4.,5.,6.,7.,8.,9.]).valid())
        p=np.zeros(128);p[0]=.8;p[64]=.2
        self.assertFalse(report("tier_a_ext_graylevel_cooccurrence","tv",p).valid())

    def test_covmom_reconstruction(self):
        a=Report(0,0,0,(0,1,2),(2.,1.,2.),kind="tier_a_ext_joint_observables",space=make_layout([("cov","current",2,"covmom")],"fixed"),metric="tier_a",sample_count=2)
        a=wrap(a,None,SimpleNamespace(sync_comparison="bures",sync_comparison_view="native"))
        b=replace(a,client=1,counts=(2.,3.,18.))
        q=geometric_center([a,b],a)
        self.assertTrue(q.valid());self.assertAlmostEqual(q.counts[1],2.)
        self.assertAlmostEqual(q.counts[2]-4.,4.,places=4)
if __name__=="__main__":unittest.main()
