import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from shift_harm_analysis import summarize

class HarmTest(unittest.TestCase):
    def test_same_state(self):
        def row(s,l,a=False):
            return {"round":6,"task":0,"subset":s,"size":len(s),"actual":a,"current_loss":l,"past_loss":None}
        out=summarize([row([0],2.,True),row([1],1.),row([0,1],.5)],2)
        self.assertEqual(out["current_loss_vs_full"],1.5)
        self.assertEqual(out["current_loss_vs_random"],.5)
        self.assertEqual(out["current_loss_regret"],1.)
        self.assertIsNone(out["past_loss_vs_full"])
