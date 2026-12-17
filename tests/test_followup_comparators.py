import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.comparators import matrix_distance,native_distance,wrap,asymmetric
from flcore.sync.policies import Report,distance,pooled
from flcore.sync.tier_a_reports import make_layout
from types import SimpleNamespace
class FollowupComparators(unittest.TestCase):
    def test_matrices(self):
        a=np.diag([1.,4.]);b=np.diag([4.,9.]);u=np.zeros(2)
        for op in ("directed_logdet","von_neumann"):
            self.assertAlmostEqual(matrix_distance(op,u,a,u,a),0.,places=6)
            self.assertGreater(matrix_distance(op,u,a,u,b),0.)
            self.assertNotAlmostEqual(matrix_distance(op,u,a,u,b),matrix_distance(op,u,b,u,a))
    def test_typed_views(self):
        for op,kind,metric,x in (
          ("persistence_landscape","feature_rips_persistence","comparison_persistence_landscape",np.linspace(0,1,132)),
          ("betti_curve","feature_rips_persistence","comparison_betti",np.linspace(0,1,66)),
          ("graph_diffusion","activation_graph","comparison_graph_diffusion",np.eye(2).flatten()),
          ("graph_heat_trace","feature_graph_signal_energy","comparison_heat_trace",np.linspace(0,1,5)),
          ("characteristic_l2","characteristic_function_features","relative",np.linspace(0,1,16)),
          ("itakura_saito","haar_multiscale_energy","relative",np.arange(36.)+1),
          ("neyman_chi2","reference_pit","tv",np.arange(10.)+1),
          ("circular_w1","edge_orientation","tv",np.arange(8.)+1)):
            kind="tier_a_ext_"+kind
            if metric=="tv":x=x/x.sum()
            a=Report(0,0,0,tuple(range(len(x)+1)),(16.,*x),kind=kind,metric="tier_a",space=make_layout([("x","current",len(x),metric)],"test"),sample_count=16)
            b=Report(1,0,0,tuple(range(len(x)+1)),(16.,*x[::-1]),kind=kind,metric="tier_a",space=a.space,sample_count=16)
            # Identity 2x2 flattened is palindromic; use distinct PSD kernel.
            if op=="graph_diffusion":
                from dataclasses import replace
                b=replace(b,counts=(16.,.75,.25,.25,.75))
            args=SimpleNamespace(sync_comparison=op,sync_comparison_view="native")
            a,b=wrap(a,None,args),wrap(b,None,args)
            self.assertTrue(a.valid(),op);self.assertTrue(b.valid(),op)
            self.assertAlmostEqual(distance(a,a),0.)
            self.assertGreater(distance(a,b),0.)
            self.assertTrue(pooled([a,b],a).valid())
    def test_circular(self):
        kind="tier_a_ext_edge_orientation";a=np.eye(8)[0]
        d=lambda b:native_distance("circular_w1","x","tv",a,b,kind)
        self.assertAlmostEqual(d(np.eye(8)[1]),d(np.eye(8)[7]))
        self.assertGreater(d(np.eye(8)[4]),d(np.eye(8)[1]))
if __name__=="__main__":unittest.main()
