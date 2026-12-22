import json
import hashlib
import datetime as dt
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from incremental_fleet_coordinator import (
    Coordinator,
    CONTROL_HOSTS,
    HOSTS,
    REMOTE_INVENTORY,
    REMOTE_ATTEMPT_STATUS_READER,
    active_attempt_rows,
    attempt_progress_spec,
    canonical_row_digest,
    carry_forward_ledger_validation,
    control_inventory,
    dependencies_match,
    host_config_sha256,
    host_job,
    host_command,
    host_path,
    next_poll_delay,
    preserve_job_state_while_retrying,
    recovery_barrier_required,
    next_h100_device_index,
    round_robin_indices,
    receipt_runtime_matches,
    remote_launch,
    remote_python,
    training_progress_spec,
    implementation_fingerprint_report,
    launch_spacing_remaining,
    stall_progress_threshold,
    active_slow_round,
)
from incremental_fleet_ledger import initialize


class IncrementalFleetCoordinatorTests(unittest.TestCase):
    def test_dispatch_device_order_rotates_after_each_launch(self):
        self.assertEqual(round_robin_indices(4, 0), [0, 1, 2, 3])
        self.assertEqual(round_robin_indices(4, 1), [1, 2, 3, 0])
        self.assertEqual(round_robin_indices(2, 2), [0, 1])
        self.assertEqual(round_robin_indices(0, 0), [])

    def test_launch_spacing_is_sixty_seconds_and_recovers_from_durable_timestamp(self):
        now = dt.datetime(2026, 12, 22, 12, 0, 0, tzinfo=dt.timezone.utc)
        self.assertEqual(launch_spacing_remaining(None, now), 0)
        self.assertEqual(launch_spacing_remaining("2026-12-22T11:59:20+00:00", now), 20)
        self.assertEqual(launch_spacing_remaining("2026-12-22T11:58:59+00:00", now), 0)

    def test_stall_threshold_uses_measured_round_runtime(self):
        self.assertEqual(stall_progress_threshold({"round_seconds": 4459}, [5200]), 10400)
        self.assertEqual(stall_progress_threshold({"round_seconds": None}, [4200, 5200]), 10400)
        self.assertEqual(stall_progress_threshold({"round_seconds": None}, []), 1800)

    def test_suspected_long_round_needs_live_session_heartbeat_and_child(self):
        status = {"no_progress_seconds": 5200, "progressed": False}
        progress = {"child_rss_bytes": 2_000_000_000}
        self.assertTrue(active_slow_round(status, progress, 20, True, 9000))
        self.assertFalse(active_slow_round(status, progress, 700, True, 9000))
        self.assertFalse(active_slow_round(status, {"child_rss_bytes": None}, 20, True, 9000))
        self.assertFalse(active_slow_round(status, progress, 20, False, 9000))

    def test_remote_gpu_inventory_queries_only_current_free_vram(self):
        self.assertIn("memory.free", REMOTE_INVENTORY)
        self.assertNotIn("memory.used", REMOTE_INVENTORY)
        self.assertNotIn("memory.total", REMOTE_INVENTORY)
        self.assertNotIn("query-compute-apps", REMOTE_INVENTORY)

    def test_implementation_fingerprint_report_rejects_stale_and_missing_rows(self):
        rows = [
            {"id": "current", "implementation_sha256": "a" * 64},
            {"id": "stale", "implementation_sha256": "b" * 64},
            {"id": "missing"},
        ]
        report = implementation_fingerprint_report(rows, "a" * 64)
        self.assertEqual(report["rows"], 3)
        self.assertEqual(report["mismatched"], 2)
        self.assertEqual(report["observed"], {"a" * 64: 1, "b" * 64: 1, "<missing>": 1})

    def test_implementation_fingerprint_report_accepts_uniform_current_rows(self):
        rows = [{"id": str(index), "implementation_sha256": "c" * 64} for index in range(4)]
        report = implementation_fingerprint_report(rows, "c" * 64)
        self.assertEqual(report["mismatched"], 0)

    def test_stale_audit_receipt_cannot_undo_queued_or_live_retry(self):
        self.assertTrue(preserve_job_state_while_retrying("NEEDS_AUDIT", "RETRY_READY"))
        self.assertTrue(preserve_job_state_while_retrying("NEEDS_AUDIT", "RUNNING"))
        self.assertTrue(preserve_job_state_while_retrying("NEEDS_AUDIT", "VERIFIED_COMPLETE"))
        self.assertFalse(preserve_job_state_while_retrying("RUNNING", "RUNNING"))
        self.assertFalse(preserve_job_state_while_retrying("NEEDS_AUDIT", "NEEDS_AUDIT"))

    def test_recovery_barrier_blocks_fresh_work_until_failed_or_stalled_work_resolves(self):
        self.assertTrue(recovery_barrier_required(["FAILED"], []))
        self.assertTrue(recovery_barrier_required([], ["STALLED_SUSPECTED"]))
        self.assertFalse(recovery_barrier_required(["RETRY_READY", "RUNNING"], ["RUNNING"]))

    def test_h100_rotation_resumes_from_last_durable_attempt(self):
        self.assertEqual(next_h100_device_index(None), 0)
        self.assertEqual(next_h100_device_index(0), 1)
        self.assertEqual(next_h100_device_index(1), 0)

    def test_cycle_result_always_has_stall_list_for_poll_interval_logic(self):
        coordinator = Coordinator.__new__(Coordinator)
        coordinator.db = Path("/unused/fleet.sqlite3")
        coordinator.control_inventories = {}
        with patch.object(coordinator, "verify_database"), \
             patch.object(coordinator, "refresh_fleet"), \
             patch.object(coordinator, "assign_suites"), \
             patch.object(coordinator, "reconcile"), \
             patch.object(coordinator, "record_gate_reviews"), \
             patch.object(coordinator, "schedule"), \
             patch("incremental_fleet_coordinator.status", return_value={"live_attempts": 0}), \
             patch("incremental_fleet_coordinator.persist_local_campaign_state"):
            result = coordinator.cycle()
        self.assertEqual(result["suspected_stalls"], [])

    def test_h100_uses_authorized_persistent_ssh_alias(self):
        self.assertEqual(HOSTS["h100"].ssh_argv, ("h100",))

    def test_remote_launch_preserves_pre_worker_bootstrap_errors(self):
        attempt = "12345678-1234-5678-1234-567812345678"
        with patch("incremental_fleet_coordinator.ssh", side_effect=["", "2468"]) as remote:
            session, pid = remote_launch(
                HOSTS["mtech"], "task_il", "job-1", attempt, 0,
                "d" * 40, "e" * 40, "f" * 64,
            )
        self.assertEqual(session, "fcl_123456781234567812345678")
        self.assertEqual(pid, 2468)
        command = remote.call_args_list[0].args[1]
        self.assertIn("research_results/.incremental_fleet/launches/", command)
        self.assertIn(attempt + ".log", command)
        self.assertIn("bash -lc", command)

    def test_kakarot_and_b550_are_control_only_not_dispatch_hosts(self):
        self.assertEqual(set(CONTROL_HOSTS), {"kakarot", "b550"})
        self.assertTrue(set(CONTROL_HOSTS).isdisjoint(HOSTS))
        self.assertEqual(CONTROL_HOSTS["b550"].ssh_argv, ("b550",))

    def test_control_inventory_uses_current_free_vram_gpu_queries(self):
        self.assertIn("memory.free", REMOTE_INVENTORY)
        self.assertNotIn("memory.total", REMOTE_INVENTORY)
        self.assertNotIn("memory.used", REMOTE_INVENTORY)
        self.assertNotIn("query-compute-apps", REMOTE_INVENTORY)
        self.assertNotIn("utilization.gpu", REMOTE_INVENTORY)
        self.assertIn("campaign_processes", REMOTE_INVENTORY)
        payload = {"host": "Kakarot", "gpus": [], "campaign_processes": []}
        with patch("incremental_fleet_coordinator.subprocess.run",
                   return_value=Mock(returncode=0, stdout=json.dumps(payload), stderr="")) as run:
            self.assertEqual(control_inventory(CONTROL_HOSTS["kakarot"]), payload)
        self.assertEqual(run.call_args.args[0][:2], ["bash", "-lc"])
        with patch("incremental_fleet_coordinator.subprocess.run",
                   return_value=Mock(returncode=255, stdout="", stderr="auth required")) as run:
            with self.assertRaisesRegex(RuntimeError, "b550 control inventory failed"):
                control_inventory(CONTROL_HOSTS["b550"])
        argv = run.call_args.args[0]
        self.assertIn("ConnectTimeout=5", argv)
        self.assertIn("PasswordAuthentication=no", argv)
        self.assertEqual(run.call_args.kwargs["timeout"], 15)

    def test_poll_delay_includes_time_spent_in_cycle(self):
        stable = {"launched": [], "failures": [], "audit": [], "suspected_stalls": []}
        active = {**stable, "launched": ["job"]}
        self.assertEqual(next_poll_delay(180, stable), 120)
        self.assertEqual(next_poll_delay(325, stable), 0)
        self.assertEqual(next_poll_delay(8, active), 12)
        self.assertEqual(next_poll_delay(25, active), 0)

    def test_poll_delay_stays_active_for_existing_recovery_work(self):
        stable = {"launched": [], "failures": [], "audit": [], "suspected_stalls": []}
        stalled = {**stable, "ledger_status": {
            "jobs_by_state": {"STALLED_SUSPECTED": 1},
            "attempts_by_state": {"STALLED_SUSPECTED": 1},
        }}
        retry_ready = {**stable, "ledger_status": {
            "jobs_by_state": {"RETRY_READY": 2},
            "attempts_by_state": {},
        }}
        self.assertEqual(next_poll_delay(8, stalled), 12)
        self.assertEqual(next_poll_delay(8, retry_ready), 12)

    def test_historical_attempt_audits_do_not_keep_polling_active(self):
        result = {"launched": [], "failures": [], "audit": [], "suspected_stalls": [],
                  "ledger_status": {
                      "jobs_by_state": {"VERIFIED_COMPLETE": 3},
                      "attempts_by_state": {"NEEDS_AUDIT": 18},
                  }}
        self.assertEqual(next_poll_delay(180, result), 120)

    def test_training_progress_spec_uses_host_mapped_round_file_and_counts(self):
        root = Path(__file__).resolve().parents[1]
        attempt = {"kind": "train", "job_json": json.dumps({
            "id": "job", "config": {"rounds": 50, "tasks": 5},
            "command": ["/usr/bin/python3", "main.py", "--sync-output",
                        str(root / "research_results" / "run")],
        })}
        spec = training_progress_spec(HOSTS["mtech"], attempt)
        self.assertEqual(spec, {
            "rounds_path": "/home/anurag24092/Projects/FedQCL_Task/research_results/run/rounds.jsonl",
            "expected_rounds": 50,
            "expected_tasks": 5,
        })

    def test_training_progress_spec_reports_missing_output_path(self):
        attempt = {"kind": "train", "job_json": json.dumps({
            "config": {"rounds": 50, "tasks": 5}, "command": ["python", "main.py"]})}
        self.assertEqual(training_progress_spec(HOSTS["v100"], attempt),
                         {"error": "training command has no --sync-output path"})

    def test_remote_progress_reader_seeks_back_for_last_round_in_large_jsonl(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rounds = root / "research_results" / "run" / "rounds.jsonl"
            rounds.parent.mkdir(parents=True)
            with rounds.open("w") as stream:
                stream.write(json.dumps({"round": 0, "task": 0}) + "\n")
                stream.write(json.dumps({"round": 1, "task": 0,
                                         "padding": "x" * (2 * 1024 * 1024)}) + "\n")
                stream.write(json.dumps({"round": 2, "task": 1, "seconds": 4800.0}) + "\n")
            payload = {
                "attempt_ids": ["attempt"],
                "progress_specs": {"attempt": {
                    "kind": "train", "expected_rounds": 50, "expected_tasks": 5,
                    "expected_artifact_count": 0, "artifact_paths": [],
                    "rounds_path": str(rounds),
                }},
            }
            command = remote_python(REMOTE_ATTEMPT_STATUS_READER,
                                    [json.dumps(payload, separators=(",", ":")), str(root)])
            result = subprocess.run(["bash", "-lc", command], text=True,
                                    capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            progress = json.loads(result.stdout)["attempt"]["progress"]
            self.assertEqual(progress["round_records"], 3)
            self.assertEqual(progress["last_round"], 2)
            self.assertEqual(progress["last_task"], 1)
            self.assertEqual(progress["round_seconds"], 4800.0)

    def test_attempt_progress_spec_tracks_nontraining_artifacts(self):
        root = Path(__file__).resolve().parents[1]
        attempt = {"kind": "validate", "job_json": json.dumps({
            "id": "validate", "config": {}, "command": ["python", "validate.py"],
            "artifacts": [str(root / "research_data" / "set-a" / "manifest.json")],
        })}
        spec = attempt_progress_spec(HOSTS["l40"], attempt)
        self.assertEqual(spec["kind"], "validate")
        self.assertEqual(spec["expected_artifact_count"], 1)
        self.assertEqual(spec["artifact_paths"], [
            "/home/anurag/Projects/FedQCL_Task/research_data/set-a/manifest.json"])

    def _write(self, path, root, *, seed=42, python="/usr/bin/python3"):
        row = {
            "id": "job-1", "semantic_id": "suite-run", "stage": "data",
            "kind": "generate", "source_commit": "a" * 40,
            "config": {"seed": seed, "data_root": str(root / "research_data" / "set-a")},
            "command": [python, "scripts/generate.py", "--output",
                        str(root / "research_data" / "set-a")],
            "dependencies": [],
            "artifacts": [str(root / "research_data" / "set-a" / "manifest.json")],
        }
        path.write_text(json.dumps(row, sort_keys=True) + "\n")

    def test_complete_row_digest_ignores_only_host_root_and_python_executable(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            local = base / "local" / "suite.jsonl"
            remote = base / "remote" / "suite.jsonl"
            local_root = base / "kakarot" / "FedQCL_Task"
            remote_root = base / "mtech" / "FedQCL_Task"
            local.parent.mkdir()
            remote.parent.mkdir()
            local_root.mkdir(parents=True)
            remote_root.mkdir(parents=True)
            self._write(local, local_root, python="/usr/bin/python3")
            self._write(remote, remote_root, python="/opt/fedqcl/bin/python")
            self.assertEqual(canonical_row_digest([local], local_root),
                             canonical_row_digest([remote], remote_root))

    def test_complete_row_digest_detects_scientific_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            left_root = base / "left" / "FedQCL_Task"
            right_root = base / "right" / "FedQCL_Task"
            left = base / "left.jsonl"
            right = base / "right.jsonl"
            left_root.mkdir(parents=True)
            right_root.mkdir(parents=True)
            self._write(left, left_root, seed=42)
            self._write(right, right_root, seed=43)
            self.assertNotEqual(canonical_row_digest([left], left_root),
                                canonical_row_digest([right], right_root))

    def test_inventory_is_compatible_with_older_system_python_and_avoids_self_match(self):
        self.assertIn("universal_newlines=True", REMOTE_INVENTORY)
        self.assertIn("split(bytes([0]))", REMOTE_INVENTORY)
        self.assertIn("Path(arg).name=='incremental_fleet_worker.py'", REMOTE_INVENTORY)
        self.assertNotIn("'incremental_fleet_worker.py' in cmd", REMOTE_INVENTORY)

    def test_remote_path_and_command_mapping_preserve_non_repo_arguments(self):
        host = HOSTS["mtech"]
        local_script = str(Path(__file__).resolve().parents[1] / "scripts" / "generate.py")
        mapped = host_command(host, ["/usr/bin/python3", local_script,
                                     "--output", "/tmp/external-output"])
        self.assertEqual(mapped[0], host.python)
        self.assertEqual(mapped[1], str(Path(host.root) / "scripts" / "generate.py"))
        self.assertEqual(mapped[3], "/tmp/external-output")
        self.assertEqual(host_path(host, "/tmp/external-output"), "/tmp/external-output")

    def test_worker_job_hash_uses_host_resolved_nested_paths(self):
        host = HOSTS["mtech"]
        local_root = str(Path(__file__).resolve().parents[1])
        job = {"command": ["/usr/bin/python3", f"{local_root}/scripts/train.py",
                           "--out", f"{local_root}/research_results/run"],
               "config": {"data_root": f"{local_root}/research_data/suite"},
               "artifacts": [f"{local_root}/research_results/run/summary.json"]}
        resolved = host_job(host, job)
        self.assertEqual(resolved["command"][0], host.python)
        self.assertEqual(resolved["config"]["data_root"],
                         f"{host.root}/research_data/suite")
        self.assertEqual(resolved["artifacts"][0],
                         f"{host.root}/research_results/run/summary.json")

    def test_fresh_inventory_keeps_verified_ledger_only_for_same_host_identity(self):
        previous = {
            "commit": "a" * 40,
            "worker_sha256": "b" * 64,
            "ledger_check": {"valid": True, "suite_fingerprints": {}},
            "ledger_current": True,
            "checkout_compatible": True,
            "checkout_current": False,
            "worker_current": True,
        }
        fresh = {"commit": "a" * 40, "worker_sha256": "b" * 64, "gpus": []}
        self.assertTrue(carry_forward_ledger_validation(fresh, previous))
        self.assertTrue(fresh["ledger_check"]["valid"])
        self.assertTrue(fresh["ledger_current"])
        changed = {"commit": "c" * 40, "worker_sha256": "b" * 64, "gpus": []}
        self.assertFalse(carry_forward_ledger_validation(changed, previous))
        self.assertNotIn("ledger_check", changed)

    def test_receipt_config_hash_uses_host_resolved_config_paths(self):
        host = HOSTS["mtech"]
        with tempfile.TemporaryDirectory() as directory:
            local_root = Path(directory) / "kakarot-checkout"
            job = {
                "command": ["/usr/bin/python3", "scripts/generate.py"],
                "config": {"data_root": f"{local_root}/research_data/suite", "seed": 42},
            }
            with patch("incremental_fleet_coordinator.ROOT", local_root):
                resolved = host_job(host, job)["config"]
                expected = hashlib.sha256(json.dumps(
                    resolved, sort_keys=True, separators=(",", ":"), allow_nan=False
                ).encode()).hexdigest()
                original = hashlib.sha256(json.dumps(
                    job["config"], sort_keys=True, separators=(",", ":"), allow_nan=False
                ).encode()).hexdigest()
                self.assertNotEqual(expected, original)
                self.assertEqual(host_config_sha256(host, job), expected)

    def test_only_unresolved_needs_audit_attempts_remain_for_receipt_reverification(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "fleet.sqlite3"
            initialize(db)
            conn = __import__("sqlite3").connect(db)
            try:
                now = "2026-12-22T00:00:00+00:00"
                conn.execute(
                    """INSERT INTO jobs(job_id,semantic_id,suite,stage,kind,global_order,
                       execution_status,source_commit,config_hash,config_json,dependencies_json,
                       job_json,state,created_at,updated_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    ("job", "job", "task_il", "data", "generate", 1, "released", "a" * 40,
                     "b" * 64, "{}", "[]", "{}", "NEEDS_AUDIT", now, now),
                )
                conn.execute(
                    """INSERT INTO attempts(attempt_id,job_id,attempt_no,host,state,
                       command_json,environment_json,claimed_at)
                       VALUES(?,?,?,?,?,?,?,?)""",
                    ("attempt", "job", 1, "mtech", "NEEDS_AUDIT", "[]", "{}", now),
                )
                conn.execute(
                    """INSERT INTO jobs(job_id,semantic_id,suite,stage,kind,global_order,
                       execution_status,source_commit,config_hash,config_json,dependencies_json,
                       job_json,state,created_at,updated_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    ("done-job", "done-job", "domain_permuted", "pilot", "train", 2,
                     "released", "a" * 40, "b" * 64, "{}", "[]", "{}",
                     "VERIFIED_COMPLETE", now, now),
                )
                conn.execute(
                    """INSERT INTO attempts(attempt_id,job_id,attempt_no,host,state,
                       command_json,environment_json,claimed_at)
                       VALUES(?,?,?,?,?,?,?,?)""",
                    ("old-attempt", "done-job", 1, "h100", "NEEDS_AUDIT", "[]", "{}", now),
                )
                conn.commit()
            finally:
                conn.close()
            rows = active_attempt_rows(db)
            self.assertEqual([row["attempt_id"] for row in rows], ["attempt"])

    def test_receipt_runtime_matches_launch_pin_or_verified_legacy_ancestor(self):
        self.assertTrue(receipt_runtime_matches("a" * 40, "a" * 40, "b" * 40, "c" * 40))
        self.assertFalse(receipt_runtime_matches("a" * 40, "c" * 40, "b" * 40, "c" * 40))
        current = __import__("subprocess").check_output(
            ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parents[1], text=True
        ).strip()
        self.assertTrue(receipt_runtime_matches(
            None, "09e17966bbdf0e84f89000ffc8b1e8565dd81530",
            "d0f55b6cb6ed90995a4ad958ca9ff39d7feab0e0", current,
        ))

    def test_dependency_receipt_requires_exact_job_path_to_hash_mapping(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "fleet.sqlite3"
            initialize(db)
            conn = __import__("sqlite3").connect(db)
            try:
                now = "2026-12-21T00:00:00+00:00"
                artifacts = {"/remote/set/manifest.json": "a" * 64}
                conn.execute(
                    """INSERT INTO jobs(job_id,semantic_id,suite,stage,kind,global_order,
                       execution_status,source_commit,config_hash,config_json,dependencies_json,
                       job_json,state,created_at,updated_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    ("dep", "dep", "task_il", "data", "generate", 1, "released", "b" * 40,
                     "c" * 64, "{}", "[]", "{}", "VERIFIED_COMPLETE", now, now),
                )
                conn.execute(
                    """INSERT INTO attempts(attempt_id,job_id,attempt_no,host,state,
                       command_json,environment_json,claimed_at,artifacts_json)
                       VALUES(?,?,?,?,?,?,?,?,?)""",
                    ("attempt-dep", "dep", 1, "mtech", "VERIFIED_COMPLETE", "[]", "{}",
                     now, __import__("json").dumps(artifacts)),
                )
                conn.commit()
            finally:
                conn.close()
            attempt = {"job_json": __import__("json").dumps({"dependencies": ["dep"]})}
            receipt = {"dependency_artifacts_sha256": {"dep": artifacts}}
            self.assertTrue(dependencies_match(db, attempt, receipt))
            swapped_path = {"/remote/other/manifest.json": "a" * 64}
            receipt["dependency_artifacts_sha256"] = {"dep": swapped_path}
            self.assertFalse(dependencies_match(db, attempt, receipt))
            receipt["dependency_artifacts_sha256"] = {"dep": artifacts, "extra": artifacts}
            self.assertFalse(dependencies_match(db, attempt, receipt))


if __name__ == "__main__":
    unittest.main(verbosity=2)
