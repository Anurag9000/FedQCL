import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
try:import torch
except ImportError:torch=None
@unittest.skipIf(torch is None,"requires torch")
class MonitorMath(unittest.TestCase):
    def test_lag(self):
        from flcore.sync.research_monitoring import release
        h={};p=torch.tensor([[.9,.1]]);y=torch.tensor([1])
        self.assertEqual(release(h,0,0,2,p,y),[])
        self.assertEqual(release(h,1,0,2,p,y),[])
        ready=release(h,2,0,2,p,y);self.assertEqual([x["round"] for x in ready],[0])
        self.assertEqual(release(h,2,0,2,p,y),[])
        self.assertEqual([(x["round"],x["task"]) for x in release(h,3,1,2,p,y)],[(1,0)])
        self.assertEqual([(x["round"],x["task"]) for x in release(h,4,1,2,None,None)],[(2,0)])
    def test_compaction(self):
        from flcore.sync.research_monitoring import compact_quantiles
        a=torch.linspace(0,1,4096)
        q,n=compact_quantiles(a,21,32,7);b,m=compact_quantiles(a,21,32,7)
        self.assertTrue(torch.equal(q,b));self.assertEqual(n,m);self.assertLess(n,len(a));self.assertTrue((q[1:]>=q[:-1]).all())
        self.assertLess(float((q-torch.linspace(0,1,21)).abs().max()),.15)
        q,n=compact_quantiles(a[:8],21,16,7);self.assertTrue(torch.equal(q,torch.quantile(a[:8],torch.linspace(0,1,21))))
if __name__=="__main__":unittest.main()
