import sys,unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
try:
    import torch
except ImportError:torch=None
@unittest.skipIf(torch is None,"torch unavailable")
class FollowupMath(unittest.TestCase):
    def test_gain_hessian(self):
        from flcore.sync.research_followup import gain_geometry
        torch.manual_seed(7)
        h=torch.randn(6,4,dtype=torch.double);head=torch.nn.Linear(4,3).double();y=torch.arange(6)%3
        g,H=gain_geometry(h,head,y,torch.arange(4))
        f=lambda v:torch.nn.functional.cross_entropy(head(h*v),y)
        v=torch.ones(4,dtype=torch.double,requires_grad=True)
        self.assertTrue(torch.allclose(g.mean(0),torch.autograd.functional.jacobian(f,v)))
        self.assertTrue(torch.allclose(H,torch.autograd.functional.hessian(f,v)))
    def test_overlap(self):
        from flcore.sync.research_followup import subspace_overlap
        a=torch.tensor([[1.,0.],[-1.,0.],[2.,0.]])
        self.assertAlmostEqual(float(subspace_overlap(a,a)),1.)
        self.assertAlmostEqual(float(subspace_overlap(a,a.flip(1))),0.)
    def test_stein(self):
        from flcore.sync.research_followup import stein_u
        self.assertAlmostEqual(float(stein_u(torch.tensor([[0.],[1.]],dtype=torch.double))),-3*2**(-2.5))
    def test_conformal_haar_quant(self):
        from flcore.sync.research_followup import conformal_threshold,haar_profile,fake_quant
        x=torch.arange(4.)
        self.assertTrue(torch.isinf(conformal_threshold(x,.1)))
        self.assertEqual(float(conformal_threshold(x,.2)),3.)
        self.assertTrue(torch.equal(haar_profile(torch.ones(2,3,8,8)),torch.zeros(36)))
        self.assertTrue(torch.equal(fake_quant(torch.tensor([-2.,0.,2.]),4,torch.tensor(1.)),torch.tensor([-1.,0.,1.])))
    def test_mi(self):
        from flcore.sync.research_followup import binary_mi
        a=torch.tensor([0,0,1,1]);b=torch.tensor([0,1,0,1])
        self.assertAlmostEqual(float(binary_mi(a,b)),0.)
        self.assertAlmostEqual(float(binary_mi(a,a)),math.log(2))
if __name__=="__main__":unittest.main()
