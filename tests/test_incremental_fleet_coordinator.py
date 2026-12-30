import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from incremental_fleet_coordinator import (  # noqa: E402
    ACTIVE_POLL_SECONDS, DEVICE_INVENTORY_INDICES, DISABLED_EXECUTION_DEVICES, DISABLED_EXECUTION_HOSTS,
    HOSTS, Coordinator, GIB, SSH_CONNECT_TIMEOUT_SECONDS, STALE_HEARTBEAT_SECONDS, ssh,
    REMOTE_ATTEMPT_STATUS_READER, remote_attempt_status,
    rebased_artifact_digests, references_dependency_outputs, stall_progress_threshold,
    progress_event_observed,
    active_campaign_vram_high_water_bytes, device_floor, admission_floor, retry_admission_floor,
    measured_device_admission_bar, next_poll_delay, recovery_barrier_required,
    recovery_dispatch_candidates,
    dispatch_host_priority, remote_launch, retry_first_host_order, retry_reuse_only,
    receipt_only_retry_candidates, authorized_retry_device,
    inventory_host_keys,
)
from incremental_fleet_ledger import (  # noqa: E402
    claim_job, initialize, update_attempt,
)


class SSHConnectionTests(unittest.TestCase):
    def test_ssh_uses_transport_timeout_long_enough_for_proxy_route(self):
        with patch("incremental_fleet_coordinator.subprocess.run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, "", "")
            self.assertEqual(ssh(HOSTS["mtech"], "true"), "")
        command = run.call_args.args[0]
        self.assertIn(f"ConnectTimeout={SSH_CONNECT_TIMEOUT_SECONDS}", command)
        self.assertEqual(SSH_CONNECT_TIMEOUT_SECONDS, 30)

    def test_remote_attempt_status_splits_slow_host_reconciliation_batches(self):
        attempts = [{"attempt_id": f"attempt-{i}"} for i in range(7)]
        with patch("incremental_fleet_coordinator.attempt_progress_spec", return_value=None), \
             patch("incremental_fleet_coordinator.ssh", return_value="{}") as ssh_call:
            self.assertEqual(remote_attempt_status(HOSTS["mtech"], attempts), {})
        self.assertEqual(ssh_call.call_count, 3)


class CPUDispatchCycleTests(unittest.TestCase):
    def test_cpu_only_launch_returns_for_fleet_reconciliation(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "fleet.sqlite3"
            initialize(db)
            coordinator = Coordinator.__new__(Coordinator)
            coordinator.db = db
            coordinator.assign_suites = lambda: None
            coordinator.host_is_dispatchable = lambda _host: True
            coordinator.ready_for = lambda _host: [{"kind": "analysis", "state": "PENDING",
                                                    "job_id": "analysis-job"}]
            coordinator.reserve_disk_ram_ok = lambda _host, _job: (True, {})
            launched = []

            def launch(host, job, gpu):
                launched.append((host, job["job_id"], gpu))
                return len(launched) == 1

            coordinator.launch = launch
            with patch("incremental_fleet_coordinator.dispatch_host_priority",
                       return_value=["mtech"]), \
                 patch("incremental_fleet_coordinator.retry_first_host_order",
                       return_value=["mtech"]):
                coordinator.schedule()
            self.assertEqual(launched, [("mtech", "analysis-job", None)])

    def test_cpu_only_dispatch_rotates_after_the_last_host_across_cycles(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "fleet.sqlite3"
            initialize(db)
            conn = sqlite3.connect(db)
            conn.execute(
                "INSERT INTO jobs(job_id,semantic_id,suite,stage,kind,global_order,execution_status,"
                "gate_decision,source_commit,config_hash,config_json,dependencies_json,job_json,state,"
                "reason,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ("previous", "previous", "class_il", "offline-only", "analysis", 1,
                 "offline_only", None, "a" * 40, "hash", "{}", "[]",
                 json.dumps({"command": ["python", "analysis.py"]}), "PENDING",
                 None, "now", "now"),
            )
            conn.commit()
            conn.close()
            claim_job(db, "previous", host="mtech", environment={})

            coordinator = Coordinator.__new__(Coordinator)
            coordinator.db = db
            coordinator.assign_suites = lambda: None
            coordinator.host_is_dispatchable = lambda _host: True
            coordinator.ready_for = lambda host: ([{"kind": "analysis", "state": "PENDING",
                                                    "job_id": "analysis-job"}]
                                                   if host == "v100" else [])
            coordinator.reserve_disk_ram_ok = lambda _host, _job: (True, {})
            launched = []
            coordinator.launch = lambda host, job, gpu: launched.append((host, job["job_id"], gpu)) or True
            with patch("incremental_fleet_coordinator.dispatch_host_priority",
                       return_value=("h100", "mtech", "v100")), \
                 patch("incremental_fleet_coordinator.retry_first_host_order",
                       side_effect=lambda priority, _retry_hosts: priority):
                coordinator.schedule()
            self.assertEqual(launched, [("v100", "analysis-job", None)])


class HostReservationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "fleet.sqlite3"
        initialize(self.db)
        conn = sqlite3.connect(self.db)
        conn.execute(
            "INSERT INTO jobs(job_id,semantic_id,suite,stage,kind,global_order,execution_status,"
            "gate_decision,source_commit,config_hash,config_json,dependencies_json,job_json,state,"
            "reason,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("job", "job", "task_il", "pilot", "train", 1, "released", "released", "a" * 40,
             "hash", "{}", "[]", json.dumps({"command": ["python", "job.py"]}),
             "PENDING", None, "now", "now"),
        )
        conn.commit()
        conn.close()
        self.coordinator = Coordinator.__new__(Coordinator)
        self.coordinator.db = self.db

    def tearDown(self):
        self.temp.cleanup()

    def _running_attempt(self, rss=None, artifact_bytes=None, output_tree_bytes=None,
                         age_seconds=0):
        attempt = claim_job(
            self.db, "job", host="mtech", gpu_uuid="gpu", device_index=0,
            free_vram_bytes=10, environment={"reserved_ram_bytes": 4 * GIB,
                                               "reserved_disk_bytes": 2 * GIB},
        )
        update_attempt(self.db, attempt["attempt_id"], "STARTING")
        update_attempt(self.db, attempt["attempt_id"], "RUNNING")
        if rss is not None or artifact_bytes is not None or output_tree_bytes is not None:
            from datetime import datetime, timedelta, timezone
            stamp = (datetime.now(timezone.utc) - timedelta(seconds=age_seconds)).isoformat()
            conn = sqlite3.connect(self.db)
            conn.execute(
                "INSERT INTO events(observed_at,job_id,attempt_id,event,details_json) VALUES(?,?,?,?,?)",
                (stamp, "job", attempt["attempt_id"], "RUN_PROGRESS",
                 json.dumps({"observed": {"child_rss_bytes": rss,
                                           "artifact_bytes": artifact_bytes,
                                           "output_tree_bytes": output_tree_bytes}})),
            )
            conn.commit()
            conn.close()
        return attempt

    def test_subtracts_only_unconsumed_ram_estimate(self):
        self._running_attempt(rss=5 * GIB)
        ram, disk = self.coordinator.active_host_reservations("mtech")
        self.assertEqual(ram, 0)
        self.assertEqual(disk, 2 * GIB)

    def test_missing_or_stale_rss_keeps_full_ram_reservation(self):
        self._running_attempt(rss=1 * GIB, age_seconds=STALE_HEARTBEAT_SECONDS + 1)
        ram, _ = self.coordinator.active_host_reservations("mtech")
        self.assertEqual(ram, 4 * GIB)

    def test_subtracts_already_written_bytes_from_disk_reservation(self):
        self._running_attempt(artifact_bytes=8 * 1024**2,
                              output_tree_bytes=512 * 1024**2)
        _, disk = self.coordinator.active_host_reservations("mtech")
        self.assertEqual(disk, 2 * GIB - 512 * 1024**2)

    def test_persisted_progress_includes_live_output_tree_for_disk_accounting(self):
        from datetime import datetime, timezone

        attempt = self._running_attempt()
        observed = progress_event_observed({
            "artifact_bytes": 8 * 1024**2,
            "output_tree_file_count": 3,
            "output_tree_bytes": 512 * 1024**2,
        })
        conn = sqlite3.connect(self.db)
        conn.execute(
            "INSERT INTO events(observed_at,job_id,attempt_id,event,details_json) VALUES(?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(), "job", attempt["attempt_id"], "RUN_PROGRESS",
             json.dumps({"observed": observed})),
        )
        conn.commit()
        conn.close()
        _, disk = self.coordinator.active_host_reservations("mtech")
        self.assertEqual(observed["output_tree_bytes"], 512 * 1024**2)
        self.assertEqual(disk, 2 * GIB - 512 * 1024**2)

    def test_class_il_active_reservation_uses_verified_size_profile(self):
        self._running_attempt(artifact_bytes=128 * 1024**2)
        conn = sqlite3.connect(self.db)
        conn.execute("UPDATE jobs SET suite='class_il' WHERE job_id='job'")
        conn.commit()
        conn.close()
        _, disk = self.coordinator.active_host_reservations("mtech")
        self.assertEqual(disk, 3 * GIB // 2 - 128 * 1024**2)

    def test_missing_or_stale_artifact_measurement_keeps_full_disk_reservation(self):
        self._running_attempt(artifact_bytes=512 * 1024**2,
                              age_seconds=STALE_HEARTBEAT_SECONDS + 1)
        _, disk = self.coordinator.active_host_reservations("mtech")
        self.assertEqual(disk, 2 * GIB)

    def test_class_il_training_disk_allowance_uses_verified_size_profile(self):
        ram, disk = self.coordinator.resource_estimate({"suite": "class_il", "kind": "train"})
        self.assertEqual(ram, 4 * GIB)
        self.assertEqual(disk, 3 * GIB // 2)

    def test_task_il_training_disk_allowance_uses_verified_size_profile(self):
        ram, disk = self.coordinator.resource_estimate({"suite": "task_il", "kind": "train"})
        self.assertEqual(ram, 4 * GIB)
        self.assertEqual(disk, 5 * GIB // 4)

    def test_v100_task_il_reservation_keeps_its_calibrated_disk_floor(self):
        self.coordinator.host_inventories = {
            "v100": {"disk_available_bytes": 8 * GIB + 5 * GIB // 4 + 128 * 1024**2},
            "mtech": {"disk_available_bytes": 8 * GIB + 5 * GIB // 4 + 128 * 1024**2},
        }
        allowed, _ = self.coordinator.reserve_disk_ram_ok(
            "v100", {"suite": "task_il", "kind": "train"})
        blocked, reason = self.coordinator.reserve_disk_ram_ok(
            "mtech", {"suite": "task_il", "kind": "train"})
        self.assertTrue(allowed)
        self.assertFalse(blocked)
        self.assertIn("disk headroom", reason)

    def test_low_available_ram_does_not_block_dispatch(self):
        self.coordinator.host_inventories = {
            "mtech": {"ram_available_bytes": 0, "disk_available_bytes": 100 * GIB}
        }
        ok, reason = self.coordinator.reserve_disk_ram_ok(
            "mtech", {"kind": "train", "state": "PENDING"}
        )
        self.assertTrue(ok)
        self.assertIn("RAM admission disabled", reason)

    def test_disk_headroom_still_blocks_dispatch(self):
        self.coordinator.host_inventories = {
            "mtech": {"ram_available_bytes": 100 * GIB, "disk_available_bytes": 11 * GIB}
        }
        ok, reason = self.coordinator.reserve_disk_ram_ok(
            "mtech", {"kind": "train", "state": "PENDING"}
        )
        self.assertFalse(ok)
        self.assertIn("disk headroom", reason)


class CounterfactualStallThresholdTests(unittest.TestCase):
    def test_remote_progress_reader_marks_next_scheduled_counterfactual(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            attempt_id = "12345678-1234-1234-1234-123456789abc"
            attempt_dir = root / "research_results/.incremental_fleet/attempts" / attempt_id
            attempt_dir.mkdir(parents=True)
            (attempt_dir / "heartbeat.json").write_text(json.dumps({
                "state": "RUNNING", "child_pid": os.getpid(), "log_bytes": 0,
            }))
            rounds = root / "run/rounds.jsonl"
            rounds.parent.mkdir(parents=True)
            rounds.write_text("\n".join([
                json.dumps({"round": 20, "task": 2, "seconds": 32.7,
                            "large_payload": "x" * (1200 * 1024)}),
                json.dumps({"round": 21, "task": 2, "seconds": 1965.3,
                            "counterfactual_seconds": 1928.4,
                            "large_payload": "y" * (1200 * 1024)}),
                json.dumps({"round": 22, "task": 2, "seconds": 40.0,
                            "counterfactual_seconds": 0.0,
                            "large_payload": "z" * (1200 * 1024)}),
            ]) + "\n")
            payload = {
                "attempt_ids": [attempt_id],
                "progress_specs": {attempt_id: {
                    "kind": "train", "expected_rounds": 50, "expected_tasks": 5,
                    "expected_artifact_count": 0, "artifact_paths": [],
                    "output_dir": str(rounds.parent),
                    "rounds_path": str(rounds), "rounds_per_task": 10,
                    "counterfactual_rounds": [21, 23],
                }},
            }
            completed = subprocess.run(
                ["bash", "-c", REMOTE_ATTEMPT_STATUS_READER,
                 "bash", json.dumps(payload), str(root)],
                check=True, text=True, capture_output=True,
            )
            observed = json.loads(completed.stdout)[attempt_id]["progress"]
            self.assertEqual(observed["last_round"], 22)
            self.assertTrue(observed["counterfactual_pending"])
            self.assertEqual(observed["rounds_per_task"], 10)
            self.assertEqual(observed["max_counterfactual_seconds"], 1928.4)
            self.assertGreaterEqual(observed["output_tree_bytes"], rounds.stat().st_size)

    def test_scheduled_counterfactual_uses_measured_prior_task_cost(self):
        progress = {
            "round_seconds": 18.0,
            "counterfactual_pending": True,
            "last_round": 20,
            "rounds_per_task": 10,
            "expected_tasks": 5,
            "max_counterfactual_seconds": 1517.0,
            "max_counterfactual_task": 1,
        }
        threshold = stall_progress_threshold(progress)
        self.assertGreaterEqual(threshold, 2 * 1517.0 * (3 / 2))

    def test_regular_round_keeps_measured_round_grace(self):
        progress = {"round_seconds": 1200.0, "counterfactual_pending": False}
        self.assertEqual(stall_progress_threshold(progress), 2400.0)

    def test_pending_counterfactual_uses_suite_long_round_when_signal_has_no_history(self):
        progress = {"round_seconds": 35.0, "counterfactual_pending": True}
        threshold = stall_progress_threshold(
            progress, suite_peer_round_seconds=(1931.138,))
        self.assertEqual(threshold, 2 * 1931.138)

    def test_suite_long_round_grace_does_not_change_regular_rounds(self):
        progress = {"round_seconds": 35.0, "counterfactual_pending": False}
        self.assertEqual(
            stall_progress_threshold(progress, suite_peer_round_seconds=(1931.138,)),
            1800.0,
        )


class RecoveryBarrierTests(unittest.TestCase):
    def test_explicit_retry_placement_is_enforced_and_malformed_target_fails_closed(self):
        retry = {"state": "RETRY_READY", "reason": json.dumps({"evidence": {
            "authorized_host": "h100", "authorized_device_index": 1,
        }})}
        self.assertEqual(authorized_retry_device(retry), ("h100", 1))
        retry["reason"] = json.dumps({"evidence": {"authorized_host": "h100"}})
        self.assertEqual(authorized_retry_device(retry), ("", -1))
        retry["state"] = "PENDING"
        self.assertIsNone(authorized_retry_device(retry))

    def test_h100_gpu0_is_not_inventoried_or_used_for_fedqcl(self):
        self.assertIn(("h100", 0), DISABLED_EXECUTION_DEVICES)
        self.assertEqual(DEVICE_INVENTORY_INDICES["h100"], (1,))

    def test_l40_is_not_inventoried_or_used_for_fedqcl(self):
        self.assertIn("l40", DISABLED_EXECUTION_HOSTS)
        self.assertNotIn("l40", inventory_host_keys())
        self.assertIn("mtech", inventory_host_keys())
        self.assertIn("v100", inventory_host_keys())
        self.assertIn("h100", inventory_host_keys())

    def test_admission_uses_the_configured_current_free_floor(self):
        self.assertEqual(device_floor(HOSTS["mtech"], 0), 0)
        self.assertEqual(admission_floor(HOSTS["mtech"], 0), 0)
        self.assertEqual(admission_floor(HOSTS["l40"], 0), HOSTS["l40"].floors[0])
        self.assertEqual(device_floor(HOSTS["v100"], 0), 0)
        self.assertEqual(admission_floor(HOSTS["v100"], 0), 0)
        self.assertEqual(admission_floor(HOSTS["h100"], 0), 0)
        self.assertEqual(admission_floor(HOSTS["h100"], 1), 0)

    def test_retry_uses_only_configured_floor_not_historical_oom_free_vram(self):
        floor = 2_444_230_656
        job = {
            "state": "RETRY_READY",
            "reason": json.dumps({"evidence": {
                "min_current_free_vram_bytes_by_host": {"mtech": floor, "v100": 1_184_890_880}
            }}),
        }
        self.assertEqual(retry_admission_floor(HOSTS["mtech"], 0, job), 0)
        self.assertEqual(retry_admission_floor(HOSTS["v100"], 0, job), 0)
        self.assertEqual(retry_admission_floor(HOSTS["h100"], 0, job), 0)
        self.assertEqual(retry_admission_floor(HOSTS["h100"], 1, job), 0)
        job["state"] = "PENDING"
        self.assertEqual(retry_admission_floor(HOSTS["mtech"], 0, job), 0)

    def test_live_process_vram_is_recorded_without_raising_current_free_floor(self):
        gpu = {"index": 0, "process_memory": [{"pid": 1, "used_mib": 3400},
                                               {"pid": 2, "used_mib": 1000}]}
        bar, evidence = measured_device_admission_bar(HOSTS["mtech"], gpu, {"state": "PENDING"})
        self.assertEqual(bar, 0)
        self.assertEqual(evidence["live_worker_footprints_reserved"], 0.0)
        self.assertEqual(evidence["live_process_reserve_bytes"], 0)
        self.assertEqual(evidence["largest_current_live_process_vram_bytes"], 3400 * 1024**2)

    def test_live_process_bar_ignores_processes_outside_campaign_pid_set(self):
        gpu = {"index": 0, "process_memory": [{"pid": 1, "used_mib": 3400},
                                               {"pid": 99, "used_mib": 10900}]}
        bar, evidence = measured_device_admission_bar(HOSTS["v100"], gpu, {"state": "PENDING"}, {1})
        self.assertEqual(bar, 0)
        self.assertEqual(evidence["largest_current_live_process_vram_bytes"], 3400 * 1024**2)

    def test_admission_bar_preserves_floor_despite_live_worker_high_water(self):
        gpu = {"index": 1, "process_memory": [{"pid": 1, "used_mib": 3400}]}
        bar, evidence = measured_device_admission_bar(
            HOSTS["h100"], gpu, {"state": "PENDING"}, {1}, 3500 * 1024**2)
        self.assertEqual(bar, HOSTS["h100"].floors[1])
        self.assertEqual(evidence["largest_live_process_high_water_bytes"], 3500 * 1024**2)

    def test_active_process_high_water_uses_only_live_pids_after_attempt_start(self):
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "fleet.sqlite3"
            conn = sqlite3.connect(db)
            conn.executescript("""
                CREATE TABLE attempts (attempt_id TEXT, host TEXT, state TEXT, pid INTEGER,
                                       started_at TEXT, claimed_at TEXT);
                CREATE TABLE events (attempt_id TEXT, event TEXT, event_id INTEGER, details_json TEXT);
                CREATE TABLE gpu_snapshots (snapshot_id INTEGER, observed_at TEXT, host TEXT,
                    device_index INTEGER, gpu_uuid TEXT, process_memory_json TEXT);
            """)
            conn.execute("INSERT INTO attempts VALUES (?,?,?,?,?,?)", (
                "a1", "mtech", "RUNNING", 101, "2026-12-23T12:00:00+00:00",
                "2026-12-23T11:59:50+00:00"))
            conn.execute("INSERT INTO events VALUES (?,?,?,?)", (
                "a1", "RUN_PROGRESS", 1, json.dumps({"observed": {"child_pid": 102}})))
            conn.execute("INSERT INTO gpu_snapshots VALUES (?,?,?,?,?,?)", (
                1, "2026-12-23T11:59:59+00:00", "mtech", 0, "gpu-a",
                json.dumps([{"pid": 102, "used_mib": 9000}])))
            conn.execute("INSERT INTO gpu_snapshots VALUES (?,?,?,?,?,?)", (
                2, "2026-12-23T12:01:00+00:00", "mtech", 0, "gpu-a",
                json.dumps([{"pid": 102, "used_mib": 4000},
                            {"pid": 101, "used_mib": 500},
                            {"pid": 999, "used_mib": 12000}])))
            conn.commit()
            conn.close()
            peak = active_campaign_vram_high_water_bytes(
                db, "mtech", {"index": 0, "uuid": "gpu-a"}, {101, 102})
            self.assertEqual(peak, 4000 * 1024**2)

    def test_pending_queue_without_active_recovery_uses_healthy_cadence(self):
        result = {"ledger_status": {"jobs_by_state": {"PENDING": 12}}}
        self.assertEqual(next_poll_delay(5.0, result), 300.0 - 5.0)
        self.assertEqual(next_poll_delay(301.0, result), 0.0)

    def test_active_failure_recovery_keeps_fast_reconciliation_cadence(self):
        result = {"ledger_status": {"jobs_by_state": {"RETRY_READY": 1}}}
        self.assertEqual(next_poll_delay(5.0, result), ACTIVE_POLL_SECONDS - 5.0)

    def test_corrected_retry_host_precedes_fresh_work_across_fleet(self):
        priority = dispatch_host_priority(None)
        self.assertEqual(priority, ("h100", "mtech", "v100"))
        self.assertIn("l40", DISABLED_EXECUTION_HOSTS)
        self.assertEqual(
            retry_first_host_order(priority, {"mtech"}),
            ("mtech", "h100", "v100"),
        )
        self.assertEqual(
            retry_first_host_order(priority, {"v100"}),
            ("v100", "h100", "mtech"),
        )

    def test_fresh_dispatch_waits_until_retries_show_forward_progress(self):
        self.assertTrue(recovery_barrier_required(["RETRY_READY"], []))
        self.assertTrue(recovery_barrier_required(["RUNNING"], ["RETRY_UNPROVEN"]))
        self.assertFalse(recovery_barrier_required(["RUNNING", "PENDING"], []))
        self.assertTrue(recovery_barrier_required(["NEEDS_AUDIT"], []))
        self.assertTrue(recovery_barrier_required(["FAILED"], []))
        self.assertTrue(recovery_barrier_required([], ["STALLED_SUSPECTED"]))

    def test_recovery_gate_is_host_scoped_and_retries_keep_priority(self):
        h100_ready = [
            {"job_id": "retry-h100", "state": "RETRY_READY"},
            {"job_id": "fresh-h100", "state": "PENDING"},
        ]
        v100_ready = [{"job_id": "fresh-v100", "state": "PENDING"}]
        self.assertEqual(
            [row["job_id"] for row in recovery_dispatch_candidates(h100_ready, False)],
            ["retry-h100"],
        )
        self.assertEqual(
            [row["job_id"] for row in recovery_dispatch_candidates(v100_ready, False)],
            ["fresh-v100"],
        )
        self.assertEqual(recovery_dispatch_candidates(v100_ready, True), [])

    def test_reuse_only_retry_has_no_ram_admission_or_gpu_requirement(self):
        evidence = {"reuse_output_strictly_valid": True,
                    "reuse_validator_peak_rss_kib": 542300,
                    "receipt_valid": False, "receipt_artifact_count": 0,
                    "expected_artifact_count": 23}
        job = {"state": "RETRY_READY", "reason": json.dumps({"evidence": evidence}),
               "kind": "train"}
        self.assertTrue(retry_reuse_only(job))
        self.assertEqual(Coordinator.resource_estimate(job)[0], 0)
        evidence["reuse_validator_peak_rss_kib"] = 768 * 1024 + 1
        job["reason"] = json.dumps({"evidence": evidence})
        self.assertTrue(retry_reuse_only(job))
        self.assertEqual(receipt_only_retry_candidates([job]), [job])
        job["reason"] = json.dumps({"evidence": evidence})
        job["state"] = "PENDING"
        self.assertFalse(retry_reuse_only(job))
        self.assertEqual(Coordinator.resource_estimate(job)[0], 4 * GIB)


class CrossHostDependencyTests(unittest.TestCase):
    def test_primary_suite_host_uses_manifest_for_cross_host_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "fleet.sqlite3"
            initialize(db)
            dep_path = (Path(HOSTS["mtech"].root) / "research_results" / "dep" /
                        "final_summary.json")
            dep_job = {
                "id": "dep", "semantic_id": "dep", "source_commit": "a" * 40,
                "implementation_sha256": "d" * 64,
                "artifacts": [str(dep_path)], "command": ["python", "main.py"],
                "config": {},
            }
            target_job = {
                "id": "target", "semantic_id": "target", "source_commit": "a" * 40,
                "implementation_sha256": "d" * 64,
                "artifacts": [str(Path(HOSTS["v100"].root) / "research_results" /
                                   "target" / "final_summary.json")],
                "command": ["python", "main.py"], "config": {},
            }
            conn = sqlite3.connect(db)
            for order, row, deps in ((1, dep_job, []), (2, target_job, ["dep"])):
                conn.execute(
                    "INSERT INTO jobs(job_id,semantic_id,suite,stage,kind,global_order,"
                    "execution_status,gate_decision,source_commit,config_hash,config_json,"
                    "dependencies_json,job_json,state,created_at,updated_at) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (row["id"], row["semantic_id"], "class_il", "pilot", "train", order,
                     "released", "released", "a" * 40, "config", "{}", json.dumps(deps),
                     json.dumps(row), "VERIFIED_COMPLETE" if row["id"] == "dep" else "PENDING",
                     "now", "now"),
                )
            conn.execute(
                "INSERT INTO attempts(attempt_id,job_id,attempt_no,host,state,command_json,"
                "environment_json,claimed_at,finished_at,verification_json,artifacts_json) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                ("dep-attempt", "dep", 1, "mtech", "VERIFIED_COMPLETE", "[]", "{}",
                 "now", "now", "{}", json.dumps({str(dep_path): "e" * 64})),
            )
            conn.commit()
            conn.close()

            coordinator = Coordinator.__new__(Coordinator)
            coordinator.db = db
            coordinator.source_commit = "a" * 40
            coordinator.suite_hosts = {"class_il": "v100"}
            coordinator.host_inventories = {
                "v100": {"ledger_check": {"suite_fingerprints": {}}}
            }
            manifest = coordinator.verified_dependency_manifest(
                HOSTS["v100"], {"job_id": "target", "suite": "class_il",
                                "dependencies": ["dep"]})
            self.assertIsNotNone(manifest)
            mapped = manifest["dependencies"]["dep"]["artifact_sha256"]
            expected = str(Path(HOSTS["v100"].root) / "research_results" / "dep" /
                           "final_summary.json")
            self.assertEqual(mapped, {expected: "e" * 64})

    def test_retry_does_not_resume_unverified_checkpoint(self):
        with tempfile.TemporaryDirectory() as directory:
            coordinator = Coordinator.__new__(Coordinator)
            coordinator.db = Path(directory) / "fleet.sqlite3"
            coordinator.source_commit = "a" * 40
            coordinator.runtime_commit = "b" * 40
            coordinator.host_inventories = {
                "mtech": {"commit": "b" * 40, "gpus": [], "ledger_check": {"valid": True}}
            }
            coordinator.last_cycle = {}
            coordinator.last_launch_at = None
            coordinator.wait_for_launch_spacing = lambda: None
            coordinator.reserve_disk_ram_ok = lambda _host, _job: (True, "disk okay")
            coordinator.verified_dependency_manifest = lambda _host, _job: None
            job = {
                "job_id": "retry-job", "suite": "task_il", "state": "RETRY_READY",
                "kind": "train", "job": {"command": ["python", "main.py"]},
                "dependencies": [], "config": {}, "config_hash": "config-hash",
                "source_commit": "a" * 40,
            }
            gpu = {"index": 0, "uuid": "gpu-mtech", "free_mib": 20_000}
            fresh = {"commit": "b" * 40, "gpus": [gpu], "ledger_check": {"valid": True}}
            with (
                patch("incremental_fleet_coordinator.inventory", return_value=fresh),
                patch("incremental_fleet_coordinator.carry_forward_ledger_validation", return_value=True),
                patch("incremental_fleet_coordinator.active_campaign_pids", return_value=set()),
                patch("incremental_fleet_coordinator.active_campaign_vram_high_water_bytes", return_value=0),
                patch("incremental_fleet_coordinator.measured_device_admission_bar",
                      return_value=(0, {"measured_admission_bar_bytes": 0})),
                patch("incremental_fleet_coordinator.campaign_runtime_compatible", return_value=True),
                patch("incremental_fleet_coordinator.expected_host_job_sha256", return_value="c" * 64),
                patch("incremental_fleet_coordinator.suite_data_host_attestation", return_value=None),
                patch("incremental_fleet_coordinator.claim_job", return_value={"attempt_id": "attempt-1"}),
                patch("incremental_fleet_coordinator.update_attempt"),
                patch("incremental_fleet_coordinator.remote_launch", return_value=("fcl_attempt", 123)) as launch,
            ):
                coordinator.launch("mtech", job, gpu)
            self.assertFalse(launch.call_args.kwargs["resume_checkpoint"])

    def test_large_dependency_manifest_is_streamed_over_ssh_stdin(self):
        manifest = json.dumps({"payload": "x" * (300 * 1024)})
        digest = __import__("hashlib").sha256(manifest.encode()).hexdigest()
        with patch("incremental_fleet_coordinator.ssh", side_effect=["", "1234"]) as call:
            session, pid = remote_launch(
                HOSTS["v100"], "task_il", "job", "a" * 32, 0,
                "b" * 40, "c" * 40, "d" * 64,
                dependency_manifest_json=manifest,
                dependency_manifest_sha256=digest,
            )
        self.assertEqual(session, "fcl_" + "a" * 24)
        self.assertEqual(pid, 1234)
        launch_args = call.call_args_list[0]
        self.assertEqual(launch_args.kwargs["input_text"], manifest)
        self.assertLess(len(launch_args.args[1]), 2000)
        self.assertIn("cat >", launch_args.args[1])
        self.assertNotIn("x" * 100, launch_args.args[1])

    def test_verified_dependency_paths_rebase_to_consumer_checkout(self):
        source = str(Path(HOSTS["v100"].root) / "research_results" / "control" / "summary.json")
        target = str(Path(HOSTS["l40"].root) / "research_results" / "control" / "summary.json")
        self.assertEqual(rebased_artifact_digests({source: "a" * 64}, "v100", "l40"),
                         {target: "a" * 64})

    def test_secondary_dispatch_is_rejected_when_job_reads_dependency_output(self):
        root = Path(HOSTS["l40"].root)
        dep = {"command": ["python", "control.py"], "artifacts": [
            str(root / "research_results" / "control" / "summary.json")],
            "config": {"seed": 42}}
        job = {"command": ["python", "main.py"], "config": {
            "source_output": str(root / "research_results" / "control")}}
        self.assertTrue(references_dependency_outputs(HOSTS["l40"], job, [dep]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
