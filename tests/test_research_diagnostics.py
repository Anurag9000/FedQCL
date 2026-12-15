import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from research_diagnostics import decision_overlap,probe_totals
class ResearchDiagnostics(unittest.TestCase):
    def test_equal_budget_overlap(self):
        a=[{"round":0,"task":0,"selected":[0,1,2]},{"round":1,"task":0,"selected":[0,1]},{"round":2,"task":1,"selected":[0,2]}]
        b=[a[0],{"round":1,"task":0,"selected":[0,2]},a[2]]
        self.assertEqual(decision_overlap(a,b),{"matched_rounds":2,"exact_match_fraction":.5,"mean_slot_replacement_fraction":.25})
        with self.assertRaises(ValueError):decision_overlap(a,b[:-1])
        with self.assertRaises(ValueError):decision_overlap(a,[a[0],{"round":1,"task":0,"selected":[0]},a[2]])
    def test_missing_cost_and_report(self):
        result=probe_totals([{"sampled_reports":{"0":None,"1":{}},
                              "probe_cost":{"0":{"seconds":.2},"1":{"seconds":.3,"forward_examples":5}}}])
        self.assertEqual(result["available_reports"],1)
        self.assertEqual(result["report_opportunities"],2)
        self.assertAlmostEqual(result["probe_seconds_sum"],.5)
        self.assertEqual(result["probe_forward_examples_sum"],5)
        self.assertIsNone(result["probe_backward_examples_sum"])
if __name__=="__main__":unittest.main()
