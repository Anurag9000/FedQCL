import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
import torch
from flcore.sync.shift_signals import composition,factorization,pit,texture,coverage
class ShiftSignals(unittest.TestCase):
    def test_composition(self):
        y=torch.tensor([0,1,1,1]);ry=torch.tensor([0,0,0,1])
        l=torch.where(y==0,.1,.5);rl=torch.where(ry==0,.1,.5)
        q=composition(y,l,ry,rl,2)
        self.assertAlmostEqual(float(q[0]),.2,places=6)
        self.assertAlmostEqual(float(q[1]),0.,places=6)
    def test_factorization(self):
        a=torch.randn(12,4);e=torch.randn(12,3)
        q=factorization(a,e,a,e)
        self.assertTrue(torch.allclose(q,torch.zeros_like(q)))
        q=factorization(a+1,e+1,a,e)
        self.assertGreater(float(q[-1]),0.)
    def test_pit(self):
        a=torch.tensor([[0.],[1.],[2.]])
        self.assertTrue(torch.allclose(pit(a,a).flatten(),torch.tensor([1/6,1/2,5/6])))
    def test_texture(self):
        x=torch.randn(4,3,32,32)
        for name,size in (("local_binary_texture",256),("graylevel_cooccurrence",128),("edge_orientation",8)):
            q=texture(x,name);self.assertEqual(len(q),size);self.assertAlmostEqual(float(q.sum()),1.,places=6)
    def test_coverage(self):
        a=torch.arange(8.).reshape(-1,1);q=coverage(a,a)
        self.assertEqual(q.tolist(),[0.,0.])
        self.assertEqual(coverage(a,a+100).tolist(),[1.,1.])
if __name__=="__main__":unittest.main()
