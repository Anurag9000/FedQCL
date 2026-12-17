import sys,unittest
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/"scripts"),str(Path(__file__).resolve().parents[1]/"system")]
from research_outcome_analysis import decision_agreement,matched_key

class NativeReplay(unittest.TestCase):
    def test_missing_scores_and_mandatory_clients(self):
        x={"round":1,"task":0,"available":[0,1,2,3],"due":[0],"selected":[0,1],"scores":{"0":None,"1":.2,"2":.4,"3":None}}
        y={"round":1,"task":0,"available":[0,1,2,3],"due":[0],"selected":[0,2],"scores":{"0":None,"1":.4,"2":.2,"3":.3}}
        r=decision_agreement([x],[y])
        self.assertEqual(r["matched_nonbootstrap_rounds"],1)
        self.assertEqual(r["voluntary_mean_jaccard"],0.)
        self.assertAlmostEqual(r["score_mask_agreement"],2/3)
        self.assertEqual(r["common_finite_scores"],2)
        self.assertIsNone(r["mean_within_round_spearman"])

    def test_budget_matching(self):
        self.assertNotEqual(matched_key({"k":1},"A01-M1"),matched_key({"k":2},"A01-M1"))

if __name__=="__main__":unittest.main()
