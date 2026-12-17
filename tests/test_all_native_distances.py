"""Nonidentical valid mathematical objects for every registered alternative.

This complements extraction tests. It explicitly executes native_distance
rather than relying on identical-array shortcuts or claiming real-data power.
"""
import sys,unittest,math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.comparison_registry import native_operators,compatible_block,ORIGINAL_KINDS
from flcore.sync.expanded_registry import ALL_KINDS
from flcore.sync.comparators import native_distance,asymmetric

def fixtures(i,op):
    p=np.arange(1.,9.);q=p[::-1].copy();p/=p.sum();q/=q.sum()
    A=np.diag([1.,2.,4.,8.]);B=np.diag([8.,4.,2.,1.])
    mu=np.array([.2,.3,.4,.5]);nu=np.array([.8,.5,.2,.1])
    v=np.arange(1.,9.);w=np.r_[v[2:],v[:2]]
    tvn=10 if i==185 else 4 if i==221 else 3 if i==226 else 4 if i==65 else 5 if i==217 else 4 if i==193 else 256 if i==173 else 128 if i==174 else 64 if i in (74,176) else 10 if i==181 else 20 if i==251 else 8
    p2=np.arange(1.,tvn+1);p2/=p2.sum();q2=p2[::-1].copy()
    if i==174:
        p2=(.5*p2.reshape(2,64)/p2.reshape(2,64).sum(1,keepdims=True)).ravel()
        q2=(.5*q2.reshape(2,64)/q2.reshape(2,64).sum(1,keepdims=True)).ravel()
    if i==2:
        p=(p.reshape(2,4)/p.reshape(2,4).sum(1,keepdims=True)).ravel()
        q=(q.reshape(2,4)/q.reshape(2,4).sum(1,keepdims=True)).ravel()
    yield "relative",*( (A.ravel(),B.ravel()) if op in ("principal_angles","chordal") else
         (np.arange(1.,37.),np.arange(36.,0.,-1.)) if op=="itakura_saito" else
         (np.array([.2,-1.]),np.array([.6,1.])) if op=="exact_crossmatch" else
         (np.array([.2,.1]),np.array([.6,.3])) if op in ("higher_criticism","berk_jones") else
         (np.array([.2,.3,1.]),np.array([.4,.5,2.])) if op=="generalized_graph_edge_count" else
         (np.array([.2,.3,.4,.5]),np.array([.4,.3,.2,.1])) if op=="compensation_profile" else
         (np.array([.8,.4,.5,-.2]),np.array([.7,.2,-.5,.3])) if op=="cca_profile_l2" else
         (np.array([.2,.01,.03,1.]),np.array([.8,.02,.05,2.])) if op=="uncertainty_lcb" else
         (np.linspace(-.9,.9,16),np.linspace(.8,-.8,16)) if op=="characteristic_l2" else (v,w))
    yield "unit_l1",p,q
    yield "tv",p2,q2
    yield "js",p,q
    yield "comparison_probability_rows",p.reshape(2,4).ravel()/np.repeat(p.reshape(2,4).sum(1),4),q.reshape(2,4).ravel()/np.repeat(q.reshape(2,4).sum(1),4)
    yield "comparison_hist",p,q
    width=496 if i==242 else 5 if i in (128,163,252) else 2 if i in (202,205,247) else 4 if i in (156,203,214,217) else 1 if i==243 else 3 if i in (154,155,183,186,194,198,204,219,228,246,253) else 8
    yield "comparison_profile",np.linspace(.1,.6,width),np.linspace(.5,.2,width)
    yield "comparison_location_scale",np.r_[mu,A.diagonal()],np.r_[nu,B.diagonal()]
    yield "comparison_psd",A.ravel(),B.ravel()
    yield "cka",A.ravel(),B.ravel()
    yield "covmom",np.r_[mu,(A+np.outer(mu,mu)).ravel()],np.r_[nu,(B+np.outer(nu,nu)).ravel()]
    yield "moments",np.r_[mu,A.diagonal()+mu**2],np.r_[nu,B.diagonal()+nu**2]
    yield "comparison_quantiles",np.arange(10.),np.arange(10.)+1.
    yield "comparison_quantile_grid",np.linspace(0,1,21),np.linspace(.2,1.3,21)
    yield "comparison_path",np.arange(12.),np.arange(12.)[::-1].copy()
    yield "comparison_rff",v,w
    yield "comparison_persistence_landscape",np.arange(132.)/132.,np.arange(132.)[::-1]/132.
    yield "comparison_betti",np.arange(66.)/66.,np.arange(66.)[::-1]/66.
    yield "comparison_silhouette",np.arange(66.)/66.,np.arange(66.)[::-1]/66.
    yield "comparison_graph_diffusion",np.eye(4).ravel(),(np.eye(4)*.5+.125).ravel()
    yield "comparison_heat_trace",np.linspace(.1,.9,5),np.linspace(.2,.8,5)
    yield "comparison_submass",p*.4,q*.8
    yield "comparison_anchor_matrix",np.arange(12.).reshape(4,3).ravel(),(np.arange(12.).reshape(4,3)**2).ravel()
    yield "comparison_resistance",A.ravel(),B.ravel()

class AllNativeDistances(unittest.TestCase):
    def test_probability_rows_preserve_conditioning(self):
        from flcore.sync.comparators import prob_distance
        from flcore.sync.comparison_registry import PROBABILITY,INFORMATION_OPERATORS,CHI_OPERATORS
        a=np.array([[.5,.5],[.99,.01]])
        b=np.array([[.5,.5],[.01,.99]])
        for op in (*PROBABILITY,*INFORMATION_OPERATORS,*CHI_OPERATORS):
            if op not in native_operators(2):continue
            expected=np.mean([prob_distance(op,x,y) for x,y in zip(a,b)])
            self.assertAlmostEqual(native_distance(op,"task_0","js",a.ravel(),b.ravel(),"tier_a_functional"),expected,places=12,msg=op)
        a=np.zeros((2,64));b=np.zeros_like(a)
        a[0,0]=b[0,0]=.5;a[1,0]=.5;b[1,63]=.5
        for op in (*PROBABILITY,*INFORMATION_OPERATORS,*CHI_OPERATORS):
            if op not in native_operators(174):continue
            expected=np.mean([prob_distance(op,x,y) for x,y in zip(a,b)])
            self.assertAlmostEqual(native_distance(op,"task_0","tv",a.ravel(),b.ravel(),"tier_a_ext_graylevel_cooccurrence"),expected,places=12,msg=op)
        self.assertIsNone(native_distance("kl","task_0","js",[.8,.7,.2,.3],[.5,.5,.5,.5],"tier_a_functional"))

    def test_projected_occupancy_transport_ground(self):
        a=np.array([1.,0.,0.,0.,1.,0.,0.,0.])
        b=np.array([0.,1.,0.,0.,1.,0.,0.,0.])
        self.assertAlmostEqual(native_distance("w1","task_0","comparison_probability_rows",a,b,"tier_a_ext_support_coverage"),.1)

    def test_hamming_transport_ground(self):
        a=np.eye(8)[0];b=np.eye(8)[4];c=np.eye(8)[7]
        kind="tier_a_ext_activation_patterns"
        self.assertAlmostEqual(native_distance("lbp_hamming_w1","task_0","tv",a,b,kind),.25)
        self.assertAlmostEqual(native_distance("lbp_hamming_w1","task_0","tv",a,c,kind),.5)

    def test_circular_energy_rotation(self):
        a=np.eye(8)[0];b=np.eye(8)[1];kind="tier_a_ext_edge_orientation"
        d=native_distance("energy","task_0","tv",a,b,kind)
        self.assertGreater(d,0.)
        self.assertAlmostEqual(d,native_distance("energy","task_0","tv",np.roll(a,7),np.roll(b,7),kind))

    def test_every_pair_nonidentical(self):
        for i,kind in enumerate((*ORIGINAL_KINDS,*ALL_KINDS),1):
            for op in native_operators(i):
                with self.subTest(family=i,operator=op):
                    seen=False
                    for metric,a,b in fixtures(i,op):
                        if not compatible_block(op,metric,kind):continue
                        self.assertFalse(np.array_equal(a,b))
                        val=native_distance(op,"fixture",metric,a,b,kind)
                        if val is None:continue
                        self.assertTrue(math.isfinite(val) and 0<=val<=1)
                        seen=True
                    self.assertTrue(seen,"no nonidentical mathematical view executed")
if __name__=="__main__":unittest.main()
