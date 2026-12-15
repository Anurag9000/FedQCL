import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.comparators import finite_mass_transport,native_distance
class FinalComparators(unittest.TestCase):
    def test_mass(self):
        a=np.zeros(8);b=a.copy();a[2]=.25;b[2]=1.
        self.assertAlmostEqual(finite_mass_transport(a,b,"hellinger_kantorovich"),.5,places=5)
        self.assertAlmostEqual(finite_mass_transport(a,b,"unbalanced_w1"),.75)
        self.assertAlmostEqual(finite_mass_transport(a,np.zeros(8),"hellinger_kantorovich"),.5)
        b[2]=0;b[3]=.25
        self.assertGreater(finite_mass_transport(a,b,"hellinger_kantorovich"),0)
        self.assertAlmostEqual(finite_mass_transport(a,b,"hellinger_kantorovich"),finite_mass_transport(b,a,"hellinger_kantorovich"),places=5)
    def test_procrustes(self):
        a=np.arange(12,dtype=float).reshape(4,3);b=a[:,::-1]
        self.assertLess(native_distance("orthogonal_procrustes","a","comparison_anchor_matrix",a.ravel(),b.ravel(),"tier_a_ext_anchor_procrustes_geometry"),1e-6)
    def test_sobolev(self):
        a=np.arange(6.);b=a+1
        self.assertAlmostEqual(native_distance("sobolev_path","a","comparison_path",a,b,"tier_a_ext_temporal_trajectory"),.5)
if __name__=="__main__":unittest.main()
