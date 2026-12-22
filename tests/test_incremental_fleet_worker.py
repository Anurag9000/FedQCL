import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import incremental_fleet_worker as worker
import run_campaign


class IncrementalFleetWorkerTests(unittest.TestCase):
    def test_incremental_validation_uses_the_engine_split_contract(self):
        rows = [{"round": index, "accuracy": 0.5} for index in range(50)]
        summary = {"evaluation_split": "validation"}
        config = {"sync_eval_split": "validation"}
        self.assertTrue(run_campaign.incremental_metrics_use_validation(rows, summary, config))
        self.assertFalse(run_campaign.incremental_metrics_use_validation(
            rows, summary, {"sync_eval_split": "test"}))
        self.assertFalse(run_campaign.incremental_metrics_use_validation(rows[:49], summary, config))

    def test_campaign_runner_accepts_only_orchestration_commits_after_source_pin(self):
        self.assertEqual(run_campaign.ORCHESTRATION_ONLY_FILES,
                         worker.ORCHESTRATION_ONLY_FILES)
        root = Path(__file__).resolve().parents[1]
        campaign_pin = "d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0"
        runtime = run_campaign.subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True,
        ).strip()
        self.assertTrue(run_campaign.campaign_runtime_compatible(campaign_pin, runtime))
        self.assertTrue(run_campaign.campaign_runtime_compatible(runtime, runtime))
        self.assertTrue(run_campaign.campaign_runtime_compatible(
            campaign_pin, "59c81dcbf4e360fd8b28c39d23f001ee631446dd"))

    def test_campaign_runner_rejects_nonancestor_or_scientific_runtime_changes(self):
        with mock.patch.object(run_campaign.subprocess, "run",
                               return_value=mock.Mock(returncode=1)):
            self.assertFalse(run_campaign.campaign_runtime_compatible("a" * 40, "b" * 40))
        with mock.patch.object(run_campaign.subprocess, "run",
                               return_value=mock.Mock(returncode=0)), \
                mock.patch.object(run_campaign.subprocess, "check_output",
                                  return_value="system/flcore/trainmodel/models.py\n"):
            self.assertFalse(run_campaign.campaign_runtime_compatible("a" * 40, "b" * 40))

    def test_campaign_runtime_diff_contains_only_explicitly_allowed_files(self):
        root = Path(__file__).resolve().parents[1]
        campaign_pin = "d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0"
        changed = set(worker.subprocess.check_output(
            ["git", "diff", "--name-only", campaign_pin, "HEAD"],
            cwd=root, text=True,
        ).splitlines())
        self.assertFalse(changed - worker.ORCHESTRATION_ONLY_FILES,
                         sorted(changed - worker.ORCHESTRATION_ONLY_FILES))

    def test_job_row_hash_changes_when_command_or_artifacts_change(self):
        job = {"id": "job-1", "command": ["python", "run.py"],
               "artifacts": ["results/final.json"], "config": {"seed": 42}}
        original = worker.canonical_job_sha256(job)
        self.assertEqual(worker.canonical_job_sha256(dict(job)), original)
        changed = {**job, "command": ["python", "other.py"]}
        self.assertNotEqual(worker.canonical_job_sha256(changed), original)

    def test_revision_identity_keeps_scientific_source_separate_from_control_commit(self):
        job = {"source_commit": "a" * 40}
        with mock.patch.object(worker.subprocess, "check_output", side_effect=["b" * 40, ""]), \
                mock.patch.object(worker.subprocess, "run", return_value=mock.Mock(returncode=0)):
            self.assertEqual(worker.verify_revision_identity(job, "a" * 40, "b" * 40), "b" * 40)

    def test_revision_identity_rejects_experiment_code_changes_after_pin(self):
        job = {"source_commit": "a" * 40}
        with mock.patch.object(worker.subprocess, "check_output", side_effect=["b" * 40, "system/flcore/trainmodel/models.py\n"]), \
                mock.patch.object(worker.subprocess, "run", return_value=mock.Mock(returncode=0)):
            with self.assertRaisesRegex(ValueError, "runtime revision changes experiment files"):
                worker.verify_revision_identity(job, "a" * 40, "b" * 40)

    def test_find_job_requires_exactly_one_logical_id(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "suite.jsonl"
            ledger.write_text(json.dumps({"id": "one", "config": {}}) + "\n")
            _, job = worker.find_job(ledger, "one")
            self.assertEqual(job["id"], "one")
            with self.assertRaisesRegex(ValueError, "found 0"):
                worker.find_job(ledger, "missing")

    def test_dependency_receipt_requires_strict_validity(self):
        jobs = [
            {"id": "data", "artifacts": ["manifest.json"]},
            {"id": "train", "dependencies": ["data"]},
        ]
        with mock.patch.object(worker, "valid", return_value=True), \
                mock.patch.object(worker, "artifact_digests", return_value={"manifest.json": "a" * 64}):
            self.assertEqual(worker.ensure_dependencies(jobs, jobs[1]),
                             {"data": {"manifest.json": "a" * 64}})
        with mock.patch.object(worker, "valid", return_value=False):
            with self.assertRaisesRegex(ValueError, "dependency is missing or fails strict validation"):
                worker.ensure_dependencies(jobs, jobs[1])

    def test_incomplete_outputs_are_archived_and_valid_outputs_are_left_alone(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "result"
            out.mkdir()
            (out / "partial.txt").write_text("preserve me")
            job = {"kind": "train", "artifacts": [str(out / "final_summary.json")]}
            with mock.patch.object(worker, "valid", return_value=False):
                archived = worker.archive_incomplete_output(job, "attempt-1")
            self.assertFalse(out.exists())
            self.assertEqual((Path(archived) / "partial.txt").read_text(), "preserve me")
            out.mkdir()
            (out / "final_summary.json").write_text("valid")
            with mock.patch.object(worker, "valid", return_value=True):
                self.assertIsNone(worker.archive_incomplete_output(job, "attempt-2"))
            self.assertTrue((out / "final_summary.json").is_file())

    def test_stale_validation_receipt_archive_keeps_dataset_inputs_in_place(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / "dataset"
            data.mkdir()
            (data / "manifest.json").write_text("source")
            receipt = data / "validation_receipt.json"
            receipt.write_text("stale")
            job = {"kind": "validate", "artifacts": [str(receipt)]}
            with mock.patch.object(worker, "valid", return_value=False):
                archived = worker.archive_incomplete_output(job, "attempt-validate")
            self.assertTrue((data / "manifest.json").is_file())
            self.assertFalse(receipt.exists())
            self.assertEqual((Path(archived) / receipt.name).read_text(), "stale")

    def test_local_status_is_atomic_compatible_and_retains_attempt_id(self):
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "suite.jsonl.gz"
            job = {"id": "job-1"}
            worker.write_local_status(ledger, job, exit_code=0,
                                      digests={"result": "b" * 64},
                                      dependencies={"dep": {"input": "c" * 64}},
                                      device="cuda", gpu_id="1", attempt_id="attempt-1")
            path = worker.status_path(ledger)
            state = json.loads(path.read_text())
            self.assertEqual(state["job-1"]["status"], "completed")
            self.assertEqual(state["job-1"]["fleet_attempt_id"], "attempt-1")
            self.assertEqual(state["job-1"]["device_slot"], "1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
