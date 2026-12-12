import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = (Path(__file__).resolve().parents[1]
               / "experiments" / "task_il_pdf_six_5seed"
               / "aggregate_results.py")
SPEC = importlib.util.spec_from_file_location("task_il_aggregate", MODULE_PATH)
AGGREGATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AGGREGATE)


class ResolveRunIdentityTests(unittest.TestCase):
    def setUp(self):
        self.job = {"id": "E01-01-s25719-abc123",
                    "config": {"experiment_id": "E01-01", "seed": 25719}}
        self.by_id = {self.job["id"]: self.job}
        self.by_pair = {("E01-01", 25719): self.job}
        self.expected = set(self.by_pair)

    def test_resolves_config_without_experiment_id_from_folder_job_id(self):
        pair, job = AGGREGATE.resolve_run_identity(
            Path("/results") / self.job["id"], {"seed": 25719},
            self.by_id, self.by_pair)
        self.assertEqual(pair, ("E01-01", 25719))
        self.assertIs(job, self.job)

    def test_rejects_config_seed_that_disagrees_with_ledger(self):
        with self.assertRaisesRegex(ValueError, "disagrees with ledger"):
            AGGREGATE.resolve_run_identity(
                Path("/results") / self.job["id"],
                {"experiment_id": "E01-01", "seed": 43277},
                self.by_id, self.by_pair)

    def test_rejects_unknown_folder_and_configuration(self):
        with self.assertRaisesRegex(ValueError, "not in the requested ledger"):
            AGGREGATE.resolve_run_identity(
                Path("/results/unknown"),
                {"experiment_id": "E99-99", "seed": 123},
                self.by_id, self.by_pair)

    def test_validates_round_count_from_schedule_receipt_not_config(self):
        AGGREGATE.validate_summary_round_count(
            {"rounds": 250}, {"rounds": 250}, {"rounds": 250})
        with self.assertRaisesRegex(ValueError, "does not match"):
            AGGREGATE.validate_summary_round_count(
                {"rounds": 249}, {"rounds": 250}, {"rounds": 250})


if __name__ == "__main__":
    unittest.main()
