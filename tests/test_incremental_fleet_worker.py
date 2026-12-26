import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import incremental_fleet_worker as worker
import run_campaign


class IncrementalFleetWorkerTests(unittest.TestCase):
    def test_child_execution_env_bounds_cpu_thread_pools(self):
        env = worker.child_execution_env({"PATH": "/bin", "OMP_NUM_THREADS": "64",
                                          "MKL_NUM_THREADS": "64", "CUSTOM": "kept"})
        self.assertEqual(env["PATH"], "/bin")
        self.assertEqual(env["CUSTOM"], "kept")
        for key in ("FEDQCL_WORKER_CPU_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                    "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
            self.assertEqual(env[key], "1")

    def test_child_training_command_sets_torch_thread_limits_before_entrypoint(self):
        command = ["/venv/bin/python", "main.py", "-data", "bundle", "-seed", "42"]
        launched = worker.child_execution_command(command, "train")
        self.assertEqual(launched[:2], ["/venv/bin/python", "-c"])
        self.assertIn("torch.set_num_threads(n)", launched[2])
        self.assertIn("torch.set_num_interop_threads(n)", launched[2])
        self.assertEqual(launched[3:], command[1:])
        self.assertEqual(worker.child_execution_command(command, "validate"), command)

    def test_child_training_bootstrap_applies_limits_and_preserves_arguments(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace = root / "thread-calls.txt"
            (root / "torch.py").write_text(
                "import os\n"
                "def _write(name, value):\n"
                " with open(os.environ['TORCH_TRACE'], 'a') as stream: stream.write(f'{name}={value}\\n')\n"
                "def set_num_threads(value): _write('intra', value)\n"
                "def set_num_interop_threads(value): _write('interop', value)\n"
            )
            entry = root / "entry.py"
            entry.write_text("import json,sys; print('ARGS='+json.dumps(sys.argv[1:]))\n")
            command = worker.child_execution_command(
                [sys.executable, str(entry), "--seed", "42"], "train")
            env = worker.child_execution_env({
                **os.environ, "PYTHONPATH": str(root), "TORCH_TRACE": str(trace),
            })
            result = subprocess.run(command, cwd=root, env=env, capture_output=True,
                                    text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), 'ARGS=["--seed", "42"]')
            self.assertEqual(trace.read_text().splitlines(), ["intra=1", "interop=1"])

    def test_reuse_only_retry_fails_closed_instead_of_retraining(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            job = {"id": "job", "kind": "train", "artifacts": [str(root / "out" / "final.json")],
                   "command": ["python", "main.py"], "dependencies": [], "config": {}}
            with (
                mock.patch.object(worker, "ROOT", root),
                mock.patch.object(worker, "find_job", return_value=([], job)),
                mock.patch.object(worker, "canonical_job_sha256", return_value="b" * 64),
                mock.patch.object(worker, "verify_revision_identity", return_value="d" * 40),
                mock.patch.object(worker, "ensure_dependencies", return_value={}),
                mock.patch.object(worker, "valid", return_value=False),
                mock.patch.object(worker, "archive_incomplete_output") as archive,
            ):
                with self.assertRaisesRegex(ValueError, "reuse-only"):
                    worker.run_one(
                        root / "ledger.jsonl", "job", "attempt-1", gpu_id="0",
                        campaign_source_commit="c" * 40, runtime_commit="d" * 40,
                        expected_job_sha256="b" * 64, reuse_only=True,
                    )
                archive.assert_not_called()

    def test_reuse_only_retry_reissues_receipt_without_gpu_or_training(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            artifact = root / "out" / "final.json"
            artifact.parent.mkdir()
            artifact.write_text("valid")
            job = {"id": "job", "kind": "train", "artifacts": [str(artifact)],
                   "command": ["python", "main.py"], "dependencies": [], "config": {}}
            with (
                mock.patch.object(worker, "ROOT", root),
                mock.patch.object(worker, "find_job", return_value=([job], job)),
                mock.patch.object(worker, "canonical_job_sha256", return_value="b" * 64),
                mock.patch.object(worker, "verify_revision_identity", return_value="d" * 40),
                mock.patch.object(worker, "ensure_dependencies", return_value={}),
                mock.patch.object(worker, "valid", return_value=True),
                mock.patch.object(worker, "artifact_digests", return_value={str(artifact): "a" * 64}),
                mock.patch.object(worker.subprocess, "Popen") as popen,
            ):
                code = worker.run_one(
                    root / "ledger.jsonl", "job", "attempt-1", gpu_id="0",
                    campaign_source_commit="c" * 40, runtime_commit="d" * 40,
                    expected_job_sha256="b" * 64, reuse_only=True,
                )
                self.assertEqual(code, 0)
                popen.assert_not_called()
            state = json.loads((root / "ledger.status.json").read_text())
            self.assertEqual(state["job"]["device"], "cpu-reuse")
            self.assertIsNone(state["job"]["device_slot"])
            receipt = json.loads((root / "research_results/.incremental_fleet/attempts/attempt-1/terminal_receipt.json").read_text())
            self.assertTrue(receipt["valid"])
            self.assertTrue(receipt["reused_existing_valid_artifact"])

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

    def test_campaign_runtime_ignores_generated_artifacts_but_checks_source(self):
        with mock.patch.object(run_campaign.subprocess, "run",
                               return_value=mock.Mock(returncode=0)), \
                mock.patch.object(
                    run_campaign.subprocess, "check_output",
                    return_value=("research_results/run/final_summary.json\n"
                                  "research_data/run/manifest.json\n"
                                  "docs/runbook.md\n"),
                ):
            self.assertTrue(run_campaign.campaign_runtime_compatible("a" * 40, "b" * 40))
        self.assertEqual(
            run_campaign.runtime_relevant_changes([
                "research_results/run/final_summary.json",
                "research_data/run/manifest.json",
                "system/flcore/trainmodel/models.py",
                "requirements.txt",
            ]),
            {"system/flcore/trainmodel/models.py", "requirements.txt"},
        )

    def test_campaign_runtime_diff_contains_only_explicitly_allowed_files(self):
        root = Path(__file__).resolve().parents[1]
        campaign_pin = "d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0"
        changed = set(worker.subprocess.check_output(
            ["git", "diff", "--name-only", campaign_pin, "HEAD"],
            cwd=root, text=True,
        ).splitlines())
        relevant = run_campaign.runtime_relevant_changes(changed)
        self.assertFalse(relevant - worker.ORCHESTRATION_ONLY_FILES,
                         sorted(relevant - worker.ORCHESTRATION_ONLY_FILES))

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

    def test_central_dependency_manifest_reuses_verified_hashes_without_local_outputs(self):
        dependency = {"id": "dep", "command": ["python", "control.py"],
                      "artifacts": ["/remote/results/control/summary.json"],
                      "config": {"seed": 42}}
        job = {"id": "child", "dependencies": ["dep"]}
        manifest = {
            "schema": 1, "job_id": "child", "source_commit": "a" * 40,
            "dependencies": {"dep": {
                "job_sha256": worker.canonical_job_sha256(dependency),
                "artifact_sha256": {"/remote/results/control/summary.json": "b" * 64},
            }},
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dependency.json"
            raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
            path.write_bytes(raw)
            digest = __import__("hashlib").sha256(raw).hexdigest()
            result = worker.ensure_dependencies(
                [dependency, job], job, manifest_path=path,
                manifest_sha256=digest, campaign_source_commit="a" * 40,
            )
            self.assertEqual(result, {"dep": manifest["dependencies"]["dep"]["artifact_sha256"]})
            path.write_bytes(raw + b" ")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                worker.ensure_dependencies(
                    [dependency, job], job, manifest_path=path,
                    manifest_sha256=digest, campaign_source_commit="a" * 40,
                )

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
