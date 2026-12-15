import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
try:
    import torch
    from flcore.sync.shift_signals import composition,factorization,pit,texture,coverage
except ImportError:torch=None
@unittest.skipIf(torch is None,"torch unavailable")
class ShiftSignals(unittest.TestCase):
    def test_native_comparisons(self):
        import numpy as np
        from flcore.sync.comparators import native_distance
        cases=[("upper_tail_quantile","comparison_quantile_grid",np.arange(21.),"tier_a_ext_loss_tails"),
               ("lower_tail_quantile","comparison_quantile_grid",np.arange(21.),"tier_a_ext_true_class_margin"),
               ("max_sliced_wasserstein","comparison_quantiles",np.arange(20.),"tier_a_ext_sliced_wasserstein"),
               ("derivative_functional","comparison_path",np.arange(12.),"tier_a_ext_temporal_trajectory"),
               ("kuiper","tv",np.array([.3,.5,.2]),"tier_a_ext_edge_orientation"),
               ("density_power","tv",np.array([.3,.5,.2]),"tier_a_ext_local_binary_texture"),
               ("pearson_chi2","tv",np.array([.3,.5,.2]),"tier_a_ext_reference_pit")]
        for op,metric,x,kind in cases:
            self.assertAlmostEqual(native_distance(op,"test",metric,x,x,kind),0.)
            self.assertGreater(native_distance(op,"test",metric,x,x[::-1],kind),0.)
    def test_composition(self):
        y=torch.tensor([0,1,1,1]);ry=torch.tensor([0,0,0,1])
        l=torch.where(y==0,.1,.5);rl=torch.where(ry==0,.1,.5)
        q=composition(y,l,ry,rl,2)
        self.assertAlmostEqual(float(q[0]),.2,places=6)
        self.assertAlmostEqual(float(q[1]),0.,places=6)
    def test_support_change(self):
        y=torch.tensor([0,0,2,2]);ry=torch.tensor([0,0,1,1])
        l=torch.tensor([1.,1.,4.,4.]);rl=torch.tensor([2.,2.,3.,3.])
        q=composition(y,l,ry,rl,3)
        self.assertTrue(torch.allclose(q,torch.tensor([0.,-.5,2.,-1.5,0.,.5,.5])))
        self.assertAlmostEqual(float(q[:4].sum()),float(q[4]))
    def test_ratio_and_patterns(self):
        from flcore.sync.shift_signals import ratio_ess,pattern_rarity
        rng=torch.Generator().manual_seed(7)
        a=torch.randn(24,8,generator=rng);b=a+1
        q=ratio_ess(a,b,17)
        self.assertTrue(torch.equal(q,ratio_ess(a,b,17)))
        self.assertTrue(torch.isfinite(q).all())
        self.assertTrue(0<float(q[0])<=1)
        v=pattern_rarity(a.abs(),b.abs(),9)
        self.assertEqual(len(v),5)
        self.assertIsNone(pattern_rarity(torch.ones_like(a),torch.ones_like(b),9))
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
