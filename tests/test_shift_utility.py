import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"system"))
from flcore.sync.utility import shift_novelty,shift_score

class ShiftUtility(unittest.TestCase):
    def test_causal_novelty(self):
        h={}
        a={0:{"task":0,"labels_hist":[1.,0.]}}
        self.assertEqual(shift_novelty(a,h),{0:0.})
        b={0:{"task":0,"labels_hist":[0.,1.]}}
        self.assertEqual(shift_novelty(b,h),{0:1.})
        self.assertEqual(shift_novelty({0:{"task":1,"labels_hist":[1.,0.]}},h),{0:0.})
    def test_modes(self):
        v={0:{"deterioration":{"0":1.}}};n={0:.8}
        for mode in ("novelty","joint","harm_weighted","retention","delay"):
            self.assertGreater(shift_score(mode,.1,(0,),v,n,{0:0},4,4),.1)
        self.assertEqual(shift_score("off",.1,(0,),v,n,{0:0},4,4),.1)
