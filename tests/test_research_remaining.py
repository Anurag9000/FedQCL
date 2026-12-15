import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
try:import torch
except ImportError:torch=None
@unittest.skipIf(torch is None,"requires torch")
class RemainingMath(unittest.TestCase):
    def test_gauge(self):
        from flcore.trainmodel.resnet import BasicBlock
        from flcore.sync.research_remaining import canonical
        b=BasicBlock(4,4).eval();x=torch.randn(2,4,8,8)
        with torch.no_grad():
            a,c=canonical(b);p=b(x);scale=torch.tensor([.5,2.,3.,4.])
            b.bn1.weight.mul_(scale);b.bn1.bias.mul_(scale);b.conv2.weight.div_(scale[None,:,None,None])
            u,v=canonical(b)
            self.assertTrue(torch.allclose(a,u,atol=1e-6));self.assertTrue(torch.allclose(c,v,atol=1e-6))
            self.assertTrue(torch.allclose(p,b(x),atol=1e-6))
    def test_reparameterization_control(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
        from flcore.trainmodel.resnet import ResNet18_dpp
        from reparameterization_control import compare
        torch.set_num_threads(1);torch.manual_seed(13)
        m=ResNet18_dpp(2,2).eval();before={k:v.clone() for k,v in m.state_dict().items()}
        v=compare(m,[(0,torch.randn(2,3,32,32)),(1,torch.randn(2,3,32,32))])
        for row in v[:3]:
            self.assertGreater(row["raw_conv2_relative_drift"],0.)
            self.assertLess(row["canonical_known_aligned_relative_drift"],1e-6)
            self.assertTrue(all(x["equivalent_at_tolerance"] for x in row["tasks"]))
        self.assertTrue(all(torch.equal(x,m.state_dict()[k]) for k,x in before.items()))
    def test_pid_xor(self):
        from flcore.sync.research_remaining import pid
        a=torch.tensor([0,0,1,1]);b=torch.tensor([0,1,0,1])
        np.testing.assert_allclose(pid(a,b,a^b),[0,0,0,np.log(2)],atol=1e-7)
    def test_cca_reference_fit(self):
        from flcore.sync.research_remaining import cca
        torch.manual_seed(17)
        a=torch.randn(32,4);b=torch.randn(12,4)
        q=cca(b,b,a,a)
        self.assertTrue(torch.isfinite(q).all());self.assertTrue(torch.allclose(q[1:],torch.ones(2,dtype=q.dtype),atol=1e-7))
    def test_transport(self):
        from flcore.sync.research_remaining import partial_transport,gw
        a=np.array([[0.],[1.],[2.]])
        self.assertAlmostEqual(partial_transport(a,a,1.),0.)
        self.assertAlmostEqual(gw(a,a[::-1]),0.,places=6)
        self.assertLessEqual(partial_transport(a,a+1,.5),partial_transport(a,a+1,1.))
    def test_robust(self):
        from flcore.sync.research_remaining import huber,oas,orthogonality
        self.assertLess(float(huber(torch.tensor([[0.],[0.],[100.]]))),1.)
        C,s=oas(torch.randn(12,4));self.assertGreaterEqual(float(torch.linalg.eigvalsh(C).min()),-1e-10)
        self.assertTrue(0<=s<=1);self.assertEqual(float(orthogonality(torch.eye(4))[0]),0.)
if __name__=="__main__":unittest.main()
