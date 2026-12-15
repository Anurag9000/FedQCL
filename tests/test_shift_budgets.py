import sys,unittest,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"system"),str(ROOT/"scripts")]
from shift_budget_campaign import ids
class ShiftBudgets(unittest.TestCase):
    def test_ledger(self):
        from campaign_matrix import build
        with tempfile.TemporaryDirectory() as d:
            jobs=build(Path(d)/"ledger.jsonl",comparison_axis=True,comparison_screen=True,shift_domain_screen="budgets")
            train=[j for j in jobs if j["kind"]=="train"];by={j["semantic_id"]:j for j in train}
            self.assertEqual(set(by),ids());self.assertEqual(len(train),156);self.assertEqual(len(jobs),171)
            for j in train:
                c=j["config"]
                if c["selection_mode"] in ("matched_count","matched_bytes"):
                    source=by[c["source_experiment_id"]]
                    self.assertIn(source["id"],j["dependencies"])
                    self.assertIn("--sync-count-schedule",j["command"])
                    self.assertEqual(c["stream_spec_sha256"],source["config"]["stream_spec_sha256"])
            self.assertEqual(sum(j["config"]["selection_mode"]=="threshold" for j in train),48)
