"""Independent mathematical and policy regressions for the statistical audit."""
import itertools,math,random,sys,unittest
from pathlib import Path
from dataclasses import replace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.policies import Report,distance,pooled,central_peer_select,peer_select,gradient_coalition_select
from flcore.sync.tier_a_reports import make_layout
from flcore.sync.wire import pack,unpack

class AuditMath(unittest.TestCase):
    def report(self,i,values,metric="covmom",kind="audit"):
        return Report(i,0,0,tuple(range(len(values))),tuple(values),kind=kind,
                      space=make_layout([("x","current",len(values)-1,metric)],"audit_test"),
                      sample_count=int(values[0]),metric="tier_a")
    def test_nested_fusion_coverage_is_task_level(self):
        from flcore.sync.tier_a_reports import make_layout,support_summary
        from flcore.sync.policies import Report,distance
        def r(client,mode,depths):
            layout=[];counts=[]
            for k,depth in enumerate(depths):
                for j in range(3):
                    layout.append((f"task_{k}:fusion_{j}","current" if k==1 else "past",1,"unit_l1" if j==0 else "optional_unit_l1"))
                    counts.extend((4.,.2+.1*client) if j<=depth else (0.,0.))
            return Report(client,1,1,tuple(range(len(counts))),tuple(counts),kind="tier_a_ext_reference_normalized_fusion",metric="tier_a",space=make_layout(layout,"test:fusion_compare="+mode),sample_count=4)
        a,b=r(0,"common",[2,2]),r(1,"common",[0,0])
        e=support_summary(a,b)
        self.assertAlmostEqual(e["fraction"],1/3)
        self.assertEqual(e["fusion_task_fraction"],1.)
        self.assertEqual(e["fusion_compared_depth"],{"task_0":0,"task_1":0})
        self.assertEqual(e["fusion_prefix_overlap"],{"common":2,"union":6})
        self.assertIsNone(distance(a,b))
        from dataclasses import replace
        self.assertFalse(replace(a,counts=(0.,0.,4.,.2,*a.counts[4:])).valid())
        a,b=r(0,"full",[0,2]),r(1,"full",[0,2])
        e=support_summary(a,b)
        self.assertEqual(e["fraction"],.5)
        self.assertEqual(e["fusion_compared_depth"],{"task_1":2})
        self.assertAlmostEqual(distance(a,b),.1)
        a,b=r(0,"full",[0,2]),r(1,"full",[0,0])
        self.assertEqual(support_summary(a,b)["fraction"],0.)
        self.assertIsNone(distance(a,b))

    def test_exact_population_covariance(self):
        # Local constants -1 and +1: within-client covariance is zero, pooled
        # covariance is one; sufficient statistics retain between-client spread.
        a=self.report(0,(2.,-1.,1.));b=self.report(1,(2.,1.,1.))
        c=pooled([a,b],a)
        self.assertEqual(c.counts,(4.,0.,1.))
        self.assertEqual(c.counts[2]-c.counts[1]**2,1.)
        self.assertAlmostEqual(distance(c,self.report(2,(4.,0.,1.))),0.)
        self.assertFalse(self.report(0,(1.,1.,1.,1.)).valid())
    def test_central_equivalence_randomized(self):
        rng=random.Random(11)
        for n in range(2,8):
            ids=tuple(range(n))
            for _ in range(10):
                rs={i:None if rng.random()<.2 else self.report(i,(4.,rng.random(),rng.random()+1)) for i in ids}
                last={i:rng.randrange(5) for i in ids}
                due=tuple(sorted((i for i in ids if last[i]==0),key=lambda i:(last[i],i)))
                for k in (None,*range(1,n+1)):
                    for obj in ("coverage","distance"):
                        self.assertEqual(central_peer_select(ids,last,due,rs,.1,k,objective=obj),
                                         peer_select(ids,last,due,rs,.1,k,objective=obj))
    def test_coalition_mean_not_minimum_cancellation(self):
        # The population gradient is 1/3, not 4 or -4; best size-one proxy is 1.
        rs={i:self.report(i,(1.,v),"relative","tier_a_gradients") for i,v in enumerate((4.,-4.,1.))}
        self.assertEqual(gradient_coalition_select(range(3),{},(),rs,1),(2,))
        self.assertEqual(gradient_coalition_select(range(3),{},(1,),rs,1),(1,))
        rs[0]=None
        self.assertEqual(gradient_coalition_select(range(3),{},(),rs,1),(0,))
    def test_hidden_preactivation_and_equal_marginals(self):
        import numpy as np
        self.assertEqual(np.maximum(-1.,0),np.maximum(-10.,0))
        self.assertAlmostEqual(distance(self.report(0,(1.,-1.,1.)),self.report(1,(1.,-10.,100.))),9/22)
        # Same zero mean and variance, different off-diagonal second moments.
        a=self.report(0,(4.,0.,0.,1.,0.,0.,1.))
        b=self.report(1,(4.,0.,0.,1.,.8,.8,1.))
        self.assertGreater(distance(a,b),0.)
    def test_model_fisher_and_xor(self):
        try:import torch
        except ImportError:self.skipTest("requires torch")
        from flcore.sync.audit_signals import model_fisher,info
        des=torch.tensor([[1.,2.],[2.,-1.]])
        p=torch.tensor([[.2,.8],[.7,.3]])
        expected=torch.zeros(4,4)
        for x,q in zip(des,p):
            for label in range(2):
                v=(q-torch.nn.functional.one_hot(torch.tensor(label),2))[:,None]*x[None,:]
                v=v.flatten();expected+=q[label]*(v[:,None]*v[None,:])/len(des)
        self.assertTrue(torch.allclose(model_fisher(des,p),expected,atol=1e-6))
        independent=torch.tensor(list(itertools.product((0,1),repeat=3)))
        xor=independent[independent[:,2]==(independent[:,0]^independent[:,1])]
        self.assertAlmostEqual(float(info(independent)[2]),0.,places=6)
        self.assertAlmostEqual(float(info(xor)[2]),math.log(2),places=6)
    def test_stable_loss_different_gradient_curvature(self):
        # Scalar square-loss example, analytic ground truth.
        for x,g,h in ((1.,-1.,1.),(3.,-3.,9.)):
            self.assertEqual(.5*(0*x-1)**2,.5)
            self.assertEqual((0*x-1)*x,g)
            self.assertEqual(x*x,h)
if __name__=="__main__":unittest.main()
