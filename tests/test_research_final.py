import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
try:import torch
except ImportError:torch=None
@unittest.skipIf(torch is None,"requires torch")
class FinalMath(unittest.TestCase):
    def test_lineage(self):
        from flcore.sync.research_final import lineage
        torch.manual_seed(2);x=torch.randn(32,4);y=torch.randn(20,4);p=torch.tensor([2,0,3,1])
        q=lineage(x,x[:,p],y,y[:,p]);self.assertAlmostEqual(float(q[0]),1.,places=6)
    def test_kronecker(self):
        from flcore.sync.research_final import kronecker
        a=torch.randn(3,2,1,1);b=torch.randn(1,1,3,3)
        self.assertLess(float(kronecker(a*b)[0]),1e-6)
    def test_label_shift(self):
        from flcore.sync.research_final import label_shift
        q,r,s,c=label_shift(np.eye(2),np.array([.8,.2]))
        np.testing.assert_allclose(q,[.797,.203],atol=.004);self.assertAlmostEqual(q.sum(),1.)
        self.assertGreater(s,0)
    def test_fisher(self):
        from flcore.sync.research_final import fisher_gap
        h=torch.ones(2,1);p=torch.full((2,2),.5);y=torch.tensor([0,1])
        self.assertAlmostEqual(float(fisher_gap(h,p,y)[0]),0.)
    def test_calibration_local_residual_detects_label_shift(self):
        from flcore.sync.research_final import calibration
        rp=torch.tensor([[.9,.1],[.8,.2],[.7,.3],[.6,.4]])
        ry=torch.tensor([0,0,1,1])
        p=rp.clone()
        a=calibration(p,torch.zeros(4,dtype=torch.long),rp,ry,"local")
        b=calibration(p,torch.ones(4,dtype=torch.long),rp,ry,"local")
        torch.testing.assert_close(a[0],b[0])
        self.assertAlmostEqual(float(b[1]-a[1]),1.)
        self.assertNotAlmostEqual(float(a[2]),float(b[2]))
        self.assertIsNone(calibration(p,ry,rp,torch.zeros_like(ry),"local"))

    def test_conditional_info(self):
        from flcore.sync.research_final import conditional_info
        a=torch.arange(32).float();g=a.clone();l=(a%2);y=torch.zeros(32,dtype=torch.long)
        q=conditional_info(a,g,l,y);self.assertAlmostEqual(float(q[0]),np.log(2),places=6)
if __name__=="__main__":unittest.main()
