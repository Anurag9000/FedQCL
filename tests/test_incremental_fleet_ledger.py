import tempfile
import unittest
import json
import sqlite3
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from incremental_fleet_ledger import (
    claim_job,
    import_campaign,
    initialize,
    prepare_retry,
    record_retry_admission_floors,
    record_retry_reuse_evidence,
    record_progress_snapshot,
    record_gpu_snapshot,
    record_host_snapshot,
    ready_jobs,
    release_gate,
    set_suite_host,
    set_suite_data_host,
    status,
    update_attempt,
)


class IncrementalFleetLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = self.root / "fleet.sqlite3"
        self.commit = "a" * 40
        self.jobs = [
            {"id": "data", "semantic_id": "suite-data", "stage": "data", "kind": "generate",
             "config": {"seed": 42}, "dependencies": [], "command": ["python", "generate"],
             "source_commit": self.commit},
            {"id": "held", "semantic_id": "suite-held", "stage": "follow-up", "kind": "train",
             "config": {"seed": 42, "k": 3}, "dependencies": ["data"],
             "command": ["python", "main.py"], "source_commit": self.commit},
            {"id": "held2", "semantic_id": "suite-held2", "stage": "follow-up", "kind": "train",
             "config": {"seed": 43, "k": 3}, "dependencies": ["data"],
             "command": ["python", "main.py"], "source_commit": self.commit},
            {"id": "offline", "semantic_id": "suite-offline", "stage": "offline-only", "kind": "analysis",
             "config": {"seed": 42}, "dependencies": ["data"],
             "command": ["python", "analyze.py"], "source_commit": self.commit},
        ]
        self.priority = [
            {"id": "data", "suite": "task_il", "global_order": 1, "execution_status": "released",
             "dependencies": [], "source_commit": self.commit},
            {"id": "held", "suite": "task_il", "global_order": 3, "execution_status": "held_for_review",
             "dependencies": ["data"], "source_commit": self.commit},
            {"id": "held2", "suite": "task_il", "global_order": 4, "execution_status": "held_for_review",
             "dependencies": ["data"], "source_commit": self.commit},
            {"id": "offline", "suite": "task_il", "global_order": 2, "execution_status": "offline_only",
             "dependencies": ["data"], "source_commit": self.commit},
        ]
        self.source_path = self.root / "suite.jsonl"
        self.priority_path = self.root / "priority.jsonl"
        self.source_path.write_text("".join(__import__("json").dumps(row) + "\n" for row in self.jobs))
        self.priority_path.write_text("".join(__import__("json").dumps(row) + "\n" for row in self.priority))
        initialize(self.db)
        import_campaign(self.db, [self.source_path], self.priority_path)

    def tearDown(self):
        self.temp.cleanup()

    def _complete(self, attempt, job_id):
        update_attempt(self.db, attempt["attempt_id"], "STARTING", pid=120)
        update_attempt(self.db, attempt["attempt_id"], "RUNNING", session_id="fcl-test")
        update_attempt(self.db, attempt["attempt_id"], "AWAITING_VERIFICATION", exit_code=0)
        update_attempt(self.db, attempt["attempt_id"], "VERIFIED_COMPLETE",
                       verification={"valid": True, "source_commit": self.commit},
                       artifacts={"sha256": "b" * 64})

    def test_import_is_idempotent_and_preserves_topological_order(self):
        result = import_campaign(self.db, [self.source_path], self.priority_path)
        self.assertTrue(result["reused"])
        self.assertEqual(result["jobs"], 4)
        self.assertEqual([row["job_id"] for row in ready_jobs(self.db)], ["data"])

    def test_import_rejects_priority_dependencies_that_differ_from_source(self):
        rows = list(self.priority)
        rows[1] = {**rows[1], "dependencies": []}
        self.priority_path.write_text("".join(__import__("json").dumps(row) + "\n" for row in rows))
        other_db = self.root / "mismatch.sqlite3"
        initialize(other_db)
        with self.assertRaisesRegex(ValueError, "priority dependency list differs"):
            import_campaign(other_db, [self.source_path], self.priority_path)

    def test_atomic_claim_allows_only_one_live_attempt(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(claim_job, self.db, "data", host="mtech") for _ in range(2)]
            outcomes = []
            for future in futures:
                try:
                    outcomes.append(future.result())
                except ValueError:
                    outcomes.append(None)
        self.assertEqual(sum(item is not None for item in outcomes), 1)
        self.assertEqual(status(self.db)["live_attempts"], 1)

    def test_dependency_and_gate_receipts_control_readiness(self):
        release_gate(self.db, "held", "released", evidence={"pilot_ids": ["pilot-1"], "valid": True})
        data = claim_job(self.db, "data", host="mtech")
        with self.assertRaisesRegex(ValueError, "dependencies are not verified"):
            claim_job(self.db, "held", host="mtech")
        self._complete(data, "data")
        self.assertEqual([row["job_id"] for row in ready_jobs(self.db)], ["offline", "held"])

    def test_offline_analysis_is_mandatory_but_waits_for_dependencies(self):
        self.assertNotIn("offline", [row["job_id"] for row in ready_jobs(self.db)])
        data = claim_job(self.db, "data", host="mtech")
        self._complete(data, "data")
        ready = [row["job_id"] for row in ready_jobs(self.db)]
        self.assertEqual(ready, ["offline"])
        analysis = claim_job(self.db, "offline", host="mtech")
        self.assertEqual(analysis["job_id"], "offline")
        self.assertIsNone(analysis["gpu_uuid"])

    def test_gate_review_preserves_missing_evidence_as_needs_audit(self):
        release_gate(self.db, "held", "held_missing_evidence",
                     evidence={"reason": "dependency receipt mismatch"})
        self.assertEqual(status(self.db)["jobs_by_state"]["NEEDS_AUDIT"], 1)
        self.assertNotIn("held", [row["job_id"] for row in ready_jobs(self.db)])

    def test_failed_attempt_is_preserved_and_retry_gets_new_identity(self):
        first = claim_job(self.db, "data", host="mtech")
        update_attempt(self.db, first["attempt_id"], "STARTING", pid=120)
        update_attempt(self.db, first["attempt_id"], "FAILED", exit_code=1,
                       failure_class="test", root_cause="intentional test failure")
        self.assertEqual(status(self.db)["jobs_by_state"]["FAILED"], 1)
        with self.assertRaisesRegex(ValueError, "diagnosis and correction"):
            prepare_retry(self.db, "data", diagnosis="", correction="", evidence={})
        prepare_retry(self.db, "data", diagnosis="test failure reproduced",
                      correction="test-only corrected input", evidence={"fixture": True})
        second = claim_job(self.db, "data", host="mtech")
        self.assertNotEqual(first["attempt_id"], second["attempt_id"])
        self.assertEqual(second["attempt_no"], 2)

    def test_user_reauthorized_not_eligible_attempt_can_be_retried_without_rewriting_history(self):
        first = claim_job(self.db, "data", host="mtech")
        update_attempt(self.db, first["attempt_id"], "STARTING", pid=120)
        update_attempt(self.db, first["attempt_id"], "INTERRUPTED", exit_code=143,
                       failure_class="user_requested_pause", root_cause="user-held run")
        conn = sqlite3.connect(self.db)
        conn.execute("UPDATE jobs SET state='NOT_ELIGIBLE',reason=? WHERE job_id='data'",
                     (json.dumps({"reason": "user hold"}),))
        conn.commit()
        original_finished = conn.execute(
            "SELECT finished_at FROM attempts WHERE attempt_id=?", (first["attempt_id"],)
        ).fetchone()[0]
        conn.close()
        with self.assertRaisesRegex(ValueError, "explicit user reauthorization"):
            prepare_retry(self.db, "data", diagnosis="user hold removed",
                          correction="start a fresh attempt", evidence={})
        evidence = {
            "prior_attempt_id": first["attempt_id"],
            "user_reauthorization": "explicitly authorized retry on H100 GPU 1",
            "authorized_host": "h100",
            "authorized_device_index": 1,
        }
        prepare_retry(self.db, "data", diagnosis="the prior attempt was user-paused",
                      correction="queue a fresh attempt on the newly authorized device",
                      evidence=evidence, allow_user_reauthorized=True)
        conn = sqlite3.connect(self.db)
        state = conn.execute("SELECT state FROM jobs WHERE job_id='data'").fetchone()[0]
        attempt_state, finished_at = conn.execute(
            "SELECT state,finished_at FROM attempts WHERE attempt_id=?", (first["attempt_id"],)
        ).fetchone()
        event = conn.execute(
            "SELECT details_json FROM events WHERE job_id='data' "
            "AND event='RETRY_DIAGNOSED_AND_QUEUED' ORDER BY event_id DESC LIMIT 1"
        ).fetchone()[0]
        conn.close()
        self.assertEqual(state, "RETRY_READY")
        self.assertEqual(attempt_state, "INTERRUPTED")
        self.assertEqual(finished_at, original_finished)
        self.assertIn("user hold", event)

    def test_audited_invalid_receipt_can_be_retried_after_correction(self):
        first = claim_job(self.db, "data", host="mtech")
        update_attempt(self.db, first["attempt_id"], "STARTING", pid=120)
        update_attempt(self.db, first["attempt_id"], "NEEDS_AUDIT", exit_code=0,
                       root_cause="artifact digest mismatch")
        prepare_retry(self.db, "data", diagnosis="remote artifact rehash disagreed",
                      correction="preserved output and repaired copied manifest",
                      evidence={"verified_sha": "d" * 64})
        second = claim_job(self.db, "data", host="mtech")
        self.assertNotEqual(first["attempt_id"], second["attempt_id"])
        self.assertEqual(second["attempt_no"], 2)

    def test_stale_failed_attempt_cannot_roll_back_a_verified_retry(self):
        first = claim_job(self.db, "data", host="mtech")
        update_attempt(self.db, first["attempt_id"], "STARTING", pid=120)
        update_attempt(self.db, first["attempt_id"], "NEEDS_AUDIT", exit_code=1,
                       root_cause="checkpoint configuration mismatch")
        prepare_retry(self.db, "data", diagnosis="checkpoint signature mismatched",
                      correction="preserve the old output and retry from a fresh run",
                      evidence={"checkpoint_resume_verified": False})
        second = claim_job(self.db, "data", host="v100")
        update_attempt(self.db, second["attempt_id"], "STARTING", pid=121)
        update_attempt(self.db, second["attempt_id"], "RUNNING")
        update_attempt(self.db, second["attempt_id"], "AWAITING_VERIFICATION", exit_code=0)
        update_attempt(self.db, second["attempt_id"], "VERIFIED_COMPLETE", exit_code=0,
                       verification={"valid": True, "source_commit": self.commit},
                       artifacts={"result.json": "b" * 64})

        update_attempt(self.db, first["attempt_id"], "FAILED", exit_code=1,
                       failure_class="incompatible_checkpoint",
                       root_cause="superseded by the verified fresh retry")

        self.assertEqual(status(self.db)["jobs_by_state"]["VERIFIED_COMPLETE"], 1)
        conn = sqlite3.connect(self.db)
        try:
            self.assertEqual(conn.execute(
                "SELECT state FROM attempts WHERE attempt_id=?", (first["attempt_id"],)
            ).fetchone()[0], "FAILED")
        finally:
            conn.close()

    def test_retry_reuse_profile_is_durable_and_only_updates_retry_ready_job(self):
        first = claim_job(self.db, "data", host="mtech")
        update_attempt(self.db, first["attempt_id"], "STARTING", pid=120)
        update_attempt(self.db, first["attempt_id"], "NEEDS_AUDIT", exit_code=0,
                       root_cause="valid output lacked a receipt")
        prepare_retry(self.db, "data", diagnosis="receipt mismatch",
                      correction="reuse strict-valid artifacts",
                      evidence={"expected_artifact_count": 2})
        record_retry_reuse_evidence(
            self.db, "data", {"reuse_output_strictly_valid": True,
                               "reuse_validator_peak_rss_kib": 50292})
        conn = sqlite3.connect(self.db)
        try:
            state, reason = conn.execute(
                "SELECT state,reason FROM jobs WHERE job_id='data'").fetchone()
            self.assertEqual(state, "RETRY_READY")
            self.assertTrue(json.loads(reason)["evidence"]["reuse_output_strictly_valid"])
            self.assertEqual(conn.execute(
                "SELECT event FROM events WHERE job_id='data' ORDER BY event_id DESC LIMIT 1"
            ).fetchone()[0], "RETRY_REUSE_PROFILED")
        finally:
            conn.close()

    def test_retry_admission_floors_are_recorded_and_never_lowered(self):
        first = claim_job(self.db, "data", host="mtech")
        update_attempt(self.db, first["attempt_id"], "STARTING", pid=120)
        update_attempt(self.db, first["attempt_id"], "FAILED", exit_code=1,
                       failure_class="oom", root_cause="verified CUDA OOM")
        prepare_retry(self.db, "data", diagnosis="verified CUDA OOM",
                      correction="wait for measured free VRAM on an authorized host",
                      evidence={"min_current_free_vram_bytes_by_host": {"mtech": 4}})
        record_retry_admission_floors(
            self.db, "data", {"mtech": 8, "v100": 8}, basis="reproduced OOM under low headroom")
        record_retry_admission_floors(
            self.db, "data", {"mtech": 2, "v100": 9}, basis="later evidence")
        conn = sqlite3.connect(self.db)
        try:
            reason = json.loads(conn.execute(
                "SELECT reason FROM jobs WHERE job_id='data'").fetchone()[0])
            self.assertEqual(reason["evidence"]["min_current_free_vram_bytes_by_host"],
                             {"mtech": 8, "v100": 9})
            self.assertEqual(conn.execute(
                "SELECT event FROM events WHERE job_id='data' ORDER BY event_id DESC LIMIT 1"
            ).fetchone()[0], "RETRY_ADMISSION_FLOORS_UPDATED")
        finally:
            conn.close()

    def test_stale_audit_reconciliation_cannot_erase_retry_ready_state(self):
        first = claim_job(self.db, "data", host="mtech")
        update_attempt(self.db, first["attempt_id"], "STARTING", pid=120)
        update_attempt(self.db, first["attempt_id"], "NEEDS_AUDIT", exit_code=0,
                       root_cause="receipt failed before strict artifact check")
        prepare_retry(self.db, "data", diagnosis="remote strict validator passed",
                      correction="reuse exact existing artifacts",
                      evidence={"reuse_output_strictly_valid": True})

        # Simulate an old coordinator cycle applying its stale snapshot to the
        # already-terminal attempt after the job has been queued for retry.
        update_attempt(self.db, first["attempt_id"], "NEEDS_AUDIT", exit_code=0,
                       root_cause="stale coordinator snapshot")
        conn = sqlite3.connect(self.db)
        try:
            state, reason = conn.execute(
                "SELECT state,reason FROM jobs WHERE job_id='data'").fetchone()
            self.assertEqual(state, "RETRY_READY")
            self.assertIn("strict validator passed", reason)
        finally:
            conn.close()

    def test_diagnosed_retry_precedes_earlier_global_order_work(self):
        data = claim_job(self.db, "data", host="mtech")
        self._complete(data, "data")
        release_gate(self.db, "held", "released", evidence={"valid": True})
        first = claim_job(self.db, "held", host="mtech", gpu_uuid="gpu-0",
                          device_index=0, free_vram_bytes=20, expected_peak_bytes=5)
        update_attempt(self.db, first["attempt_id"], "STARTING")
        update_attempt(self.db, first["attempt_id"], "FAILED", exit_code=1,
                       failure_class="test", root_cause="reproduced")
        prepare_retry(self.db, "held", diagnosis="confirmed fixture error",
                      correction="corrected fixture only", evidence={"test": True})
        self.assertEqual([row["job_id"] for row in ready_jobs(self.db)], ["held", "offline"])

    def test_suite_affinity_is_enforced_at_atomic_claim(self):
        set_suite_host(self.db, "task_il", "mtech")
        with self.assertRaisesRegex(ValueError, "assigned to mtech"):
            claim_job(self.db, "data", host="h100")

    def test_suite_placement_cannot_change_after_assignment(self):
        set_suite_host(self.db, "task_il", "mtech")
        with self.assertRaisesRegex(ValueError, "placement is immutable"):
            set_suite_host(self.db, "task_il", "h100")

    def test_secondary_host_requires_verified_unchanged_dataset_attestation(self):
        set_suite_host(self.db, "task_il", "mtech")
        with self.assertRaisesRegex(ValueError, "verified suite data"):
            claim_job(self.db, "data", host="l40")
        manifest = "a" * 64
        receipt = "b" * 64
        set_suite_data_host(self.db, "task_il", "l40",
                            manifest_sha256=manifest, receipt_sha256=receipt)
        self.assertEqual([row["job_id"] for row in ready_jobs(self.db, host="l40")], ["data"])
        attempt = claim_job(self.db, "data", host="l40")
        self.assertEqual(attempt["host"], "l40")
        with self.assertRaisesRegex(ValueError, "already differs"):
            set_suite_data_host(self.db, "task_il", "l40",
                                manifest_sha256="c" * 64, receipt_sha256=receipt)

    def test_secondary_data_attestation_requires_existing_primary_placement(self):
        with self.assertRaisesRegex(ValueError, "no primary host placement"):
            set_suite_data_host(self.db, "task_il", "l40",
                                manifest_sha256="a" * 64, receipt_sha256="b" * 64)

    def test_gpu_claim_uses_current_free_bytes_and_ignores_peak_estimates(self):
        data = claim_job(self.db, "data", host="mtech")
        self._complete(data, "data")
        release_gate(self.db, "held", "released", evidence={"valid": True})
        with self.assertRaisesRegex(ValueError, "training attempts require"):
            claim_job(self.db, "held", host="mtech")
        with self.assertRaisesRegex(ValueError, "current free-VRAM floor not met"):
            claim_job(self.db, "held", host="mtech", gpu_uuid="gpu-0", device_index=0,
                      free_vram_bytes=8, expected_peak_bytes=5, vram_floor_bytes=8)
        attempt = claim_job(self.db, "held", host="mtech", gpu_uuid="gpu-0", device_index=0,
                            free_vram_bytes=9, expected_peak_bytes=500,
                            reserved_vram_bytes=100, uncertainty_margin_bytes=500,
                            vram_floor_bytes=8)
        update_attempt(self.db, attempt["attempt_id"], "STARTING")
        conn = sqlite3.connect(self.db)
        values = conn.execute("SELECT expected_peak_bytes,reserved_vram_bytes "
                              "FROM attempts WHERE attempt_id=?", (attempt["attempt_id"],)).fetchone()
        conn.close()
        self.assertEqual(values, (0, 0))

    def test_current_free_floor_mode_ignores_all_projected_vram_values(self):
        data = claim_job(self.db, "data", host="mtech")
        self._complete(data, "data")
        release_gate(self.db, "held", "released", evidence={"valid": True})
        release_gate(self.db, "held2", "released", evidence={"valid": True})
        first = claim_job(
            self.db, "held", host="mtech", gpu_uuid="gpu-0", device_index=0,
            free_vram_bytes=9, expected_peak_bytes=10_000,
            reserved_vram_bytes=10_000, vram_floor_bytes=8,
            uncertainty_margin_bytes=10_000,
        )
        second = claim_job(
            self.db, "held2", host="mtech", gpu_uuid="gpu-0", device_index=0,
            free_vram_bytes=9, expected_peak_bytes=10_000,
            reserved_vram_bytes=10_000, vram_floor_bytes=8,
            uncertainty_margin_bytes=10_000,
        )
        self.assertNotEqual(first["attempt_id"], second["attempt_id"])
        conn = sqlite3.connect(self.db)
        conn.execute("UPDATE jobs SET state='READY' WHERE job_id='held'")
        conn.commit()
        conn.close()
        with self.assertRaisesRegex(ValueError, "current free-VRAM floor not met"):
            claim_job(
                self.db, "held", host="mtech", gpu_uuid="gpu-0", device_index=0,
                free_vram_bytes=8, vram_floor_bytes=8,
            )
        conn = sqlite3.connect(self.db)
        values = conn.execute(
            "SELECT expected_peak_bytes,reserved_vram_bytes FROM attempts "
            "WHERE attempt_id IN (?,?) ORDER BY attempt_no", (first["attempt_id"], second["attempt_id"])
        ).fetchall()
        conn.close()
        self.assertEqual(values, [(0, 0), (0, 0)])

    def test_atomic_retry_claim_uses_user_configured_vram_floor_not_oom_recommendation(self):
        data = claim_job(self.db, "data", host="mtech")
        self._complete(data, "data")
        release_gate(self.db, "held", "released", evidence={"valid": True})
        first = claim_job(self.db, "held", host="mtech", gpu_uuid="gpu-0",
                          device_index=0, free_vram_bytes=9)
        update_attempt(self.db, first["attempt_id"], "FAILED", exit_code=1,
                       failure_class="CUDA_OUT_OF_MEMORY", root_cause="measured OOM")
        recommended = 8_000_000_000
        prepare_retry(
            self.db, "held", diagnosis="counterfactual training OOM",
            correction="retry using the user-configured floor; retain OOM as diagnosis",
            evidence={"min_current_free_vram_bytes_by_host": {"mtech": recommended}},
        )
        retry = claim_job(self.db, "held", host="mtech", gpu_uuid="gpu-0", device_index=0,
                          free_vram_bytes=1)
        conn = sqlite3.connect(self.db)
        floor = conn.execute("SELECT json_extract(details_json,'$.vram_floor_bytes') FROM events "
                             "WHERE attempt_id=? AND event='ATTEMPT_CLAIMED'",
                             (retry["attempt_id"],)).fetchone()[0]
        conn.close()
        self.assertEqual(floor, 0)

    def test_stalled_attempt_is_live_but_legacy_reservation_does_not_gate_current_free(self):
        data = claim_job(self.db, "data", host="mtech")
        self._complete(data, "data")
        release_gate(self.db, "held", "released", evidence={"valid": True})
        release_gate(self.db, "held2", "released", evidence={"valid": True})
        first = claim_job(self.db, "held", host="mtech", gpu_uuid="gpu-0", device_index=0,
                          free_vram_bytes=30, expected_peak_bytes=12)
        update_attempt(self.db, first["attempt_id"], "STARTING")
        update_attempt(self.db, first["attempt_id"], "RUNNING")
        update_attempt(self.db, first["attempt_id"], "STALLED_SUSPECTED")
        self.assertEqual(status(self.db)["live_attempts"], 1)
        conn = sqlite3.connect(self.db)
        index_sql = conn.execute("SELECT sql FROM sqlite_master WHERE name=?",
                                 ("one_live_attempt_per_job_v2",)).fetchone()[0]
        conn.close()
        self.assertIn("STALLED_SUSPECTED", index_sql)
        second = claim_job(self.db, "held2", host="mtech", gpu_uuid="gpu-0", device_index=0,
                           free_vram_bytes=16, expected_peak_bytes=500,
                           reserved_vram_bytes=100, uncertainty_margin_bytes=500)
        self.assertEqual(second["job_id"], "held2")
        conn = sqlite3.connect(self.db)
        stored = conn.execute("SELECT expected_peak_bytes,reserved_vram_bytes FROM attempts "
                              "WHERE attempt_id=?", (second["attempt_id"],)).fetchone()
        conn.close()
        self.assertEqual(stored, (0, 0))

    def test_strict_completion_receipt_must_match_source(self):
        attempt = claim_job(self.db, "data", host="mtech")
        update_attempt(self.db, attempt["attempt_id"], "STARTING")
        update_attempt(self.db, attempt["attempt_id"], "RUNNING")
        update_attempt(self.db, attempt["attempt_id"], "AWAITING_VERIFICATION", exit_code=0)
        with self.assertRaisesRegex(ValueError, "source revision differs"):
            update_attempt(self.db, attempt["attempt_id"], "VERIFIED_COMPLETE",
                           verification={"valid": True, "source_commit": "c" * 40})

    def test_progress_snapshots_preserve_counters_and_measure_real_forward_progress(self):
        attempt = claim_job(self.db, "data", host="mtech")
        update_attempt(self.db, attempt["attempt_id"], "STARTING")
        update_attempt(self.db, attempt["attempt_id"], "RUNNING")
        start = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        expected = {"rounds": 50, "tasks": 5}
        observed = {"round_records": 0, "last_round": None, "last_task": None,
                    "log_bytes": 24, "child_rss_bytes": 1000}
        initial = record_progress_snapshot(
            self.db, "data", attempt["attempt_id"], expected=expected,
            observed=observed, observed_at=start.isoformat())
        unchanged = record_progress_snapshot(
            self.db, "data", attempt["attempt_id"], expected=expected,
            observed=observed, observed_at=(start + dt.timedelta(minutes=5)).isoformat())
        advanced = record_progress_snapshot(
            self.db, "data", attempt["attempt_id"], expected=expected,
            observed={**observed, "round_records": 1, "last_round": 0, "log_bytes": 64},
            observed_at=(start + dt.timedelta(minutes=10)).isoformat())
        self.assertFalse(initial["progressed"])
        self.assertFalse(unchanged["progressed"])
        self.assertGreaterEqual(unchanged["no_progress_seconds"], 299)
        self.assertTrue(advanced["progressed"])
        self.assertEqual(advanced["no_progress_seconds"], 0)
        conn = sqlite3.connect(self.db)
        rows = conn.execute("SELECT details_json FROM events WHERE attempt_id=? AND event='RUN_PROGRESS' "
                            "ORDER BY event_id", (attempt["attempt_id"],)).fetchall()
        conn.close()
        self.assertEqual(len(rows), 3)
        self.assertEqual(__import__("json").loads(rows[-1][0])["expected"], expected)
        self.assertEqual(__import__("json").loads(rows[-1][0])["observed"]["last_round"], 0)

    def test_resource_snapshots_retain_process_and_host_capacity_evidence(self):
        record_gpu_snapshot(self.db, host="h100", gpu_uuid="gpu-0", device_index=0,
                            name="H100", total_bytes=1000, used_bytes=100,
                            free_bytes=900, reservations_bytes=0, context="test",
                            process_memory=[{"pid": 12, "used_bytes": 100, "campaign": False}])
        record_host_snapshot(self.db, host="h100", total_ram_bytes=1000,
                             available_ram_bytes=700, total_disk_bytes=4000,
                             available_disk_bytes=2000, details={"source_commit": self.commit})
        conn = sqlite3.connect(self.db)
        gpu = conn.execute("SELECT process_memory_json FROM gpu_snapshots").fetchone()[0]
        host = conn.execute("SELECT available_disk_bytes FROM host_snapshots").fetchone()[0]
        conn.close()
        self.assertIn('"campaign":false', gpu)
        self.assertEqual(host, 2000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
