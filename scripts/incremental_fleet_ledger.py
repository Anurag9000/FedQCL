#!/usr/bin/env python3
"""Durable, atomic control ledger for the four-suite incremental FCL campaign.

This module is control-plane code. It does not launch experiments or access a
GPU. A single coordinator may use it from Kakarot while all training remains
on the authorized remote GPU hosts.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Iterable


ACTIVE_ATTEMPT_STATES = ("CLAIMED", "STARTING", "RUNNING", "AWAITING_VERIFICATION")
JOB_STATES = {
    "PENDING", "BLOCKED_DEPENDENCY", "READY", "CLAIMED", "STARTING", "RUNNING",
    "STALLED_SUSPECTED", "AWAITING_VERIFICATION", "INTERRUPTED", "FAILED",
    "RETRY_READY", "NEEDS_AUDIT", "VERIFIED_COMPLETE", "GATE_REJECTED", "NOT_ELIGIBLE",
}
ATTEMPT_STATES = {
    "CLAIMED", "STARTING", "RUNNING", "STALLED_SUSPECTED", "INTERRUPTED",
    "FAILED", "AWAITING_VERIFICATION", "NEEDS_AUDIT", "VERIFIED_COMPLETE",
}


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def connect(db_path: Path) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=60, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=FULL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=60000")
    return conn


def initialize(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            job_id TEXT PRIMARY KEY,
            semantic_id TEXT NOT NULL,
            suite TEXT NOT NULL,
            stage TEXT NOT NULL,
            kind TEXT NOT NULL,
            global_order INTEGER NOT NULL UNIQUE,
            execution_status TEXT NOT NULL,
            gate_decision TEXT,
            source_commit TEXT NOT NULL,
            config_hash TEXT NOT NULL,
            config_json TEXT NOT NULL,
            dependencies_json TEXT NOT NULL,
            job_json TEXT NOT NULL,
            state TEXT NOT NULL,
            reason TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attempts (
            attempt_id TEXT PRIMARY KEY,
            job_id TEXT NOT NULL REFERENCES jobs(job_id),
            attempt_no INTEGER NOT NULL,
            host TEXT NOT NULL,
            gpu_uuid TEXT,
            device_index INTEGER,
            state TEXT NOT NULL,
            command_json TEXT NOT NULL,
            environment_json TEXT NOT NULL,
            pid INTEGER,
            session_id TEXT,
            process_start TEXT,
            reserved_vram_bytes INTEGER NOT NULL DEFAULT 0,
            expected_peak_bytes INTEGER NOT NULL DEFAULT 0,
            free_vram_at_claim_bytes INTEGER,
            claimed_at TEXT NOT NULL,
            started_at TEXT,
            heartbeat_at TEXT,
            finished_at TEXT,
            exit_code INTEGER,
            failure_class TEXT,
            root_cause TEXT,
            verification_json TEXT,
            artifacts_json TEXT,
            UNIQUE(job_id, attempt_no)
        );
        CREATE UNIQUE INDEX IF NOT EXISTS one_live_attempt_per_job_v2
            ON attempts(job_id)
            WHERE state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED','AWAITING_VERIFICATION');
        CREATE INDEX IF NOT EXISTS ready_job_order ON jobs(state, global_order);
        CREATE TABLE IF NOT EXISTS gpu_snapshots (
            snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
            observed_at TEXT NOT NULL,
            host TEXT NOT NULL,
            gpu_uuid TEXT NOT NULL,
            device_index INTEGER NOT NULL,
            name TEXT NOT NULL,
            total_bytes INTEGER NOT NULL,
            used_bytes INTEGER NOT NULL,
            free_bytes INTEGER NOT NULL,
            process_memory_json TEXT NOT NULL DEFAULT '[]',
            campaign_reservations_bytes INTEGER NOT NULL DEFAULT 0,
            context TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS host_snapshots (
            snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
            observed_at TEXT NOT NULL,
            host TEXT NOT NULL,
            total_ram_bytes INTEGER NOT NULL,
            available_ram_bytes INTEGER NOT NULL,
            total_disk_bytes INTEGER NOT NULL,
            available_disk_bytes INTEGER NOT NULL,
            cpu_capacity_cores REAL,
            cpu_busy_core_equivalents REAL,
            details_json TEXT NOT NULL DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            observed_at TEXT NOT NULL,
            job_id TEXT,
            attempt_id TEXT,
            event TEXT NOT NULL,
            details_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS campaign_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(gpu_snapshots)")}
        if "process_memory_json" not in columns:
            conn.execute("ALTER TABLE gpu_snapshots ADD COLUMN process_memory_json TEXT NOT NULL DEFAULT '[]'")
    finally:
        conn.close()


def _event(conn: sqlite3.Connection, event: str, *, job_id: str | None = None,
           attempt_id: str | None = None, details: dict[str, Any] | None = None) -> None:
    conn.execute(
        "INSERT INTO events(observed_at,job_id,attempt_id,event,details_json) VALUES(?,?,?,?,?)",
        (utc_now(), job_id, attempt_id, event, canonical_json(details or {})),
    )


def record_progress_snapshot(db_path: Path, job_id: str, attempt_id: str, *,
                             expected: dict[str, Any], observed: dict[str, Any],
                             observed_at: str | None = None) -> dict[str, Any]:
    """Persist expected and observed work counters and detect forward progress.

    Progress is based on completed round records and child-log growth. Worker
    heartbeats alone do not count as training progress because the supervisor
    can remain alive while its training child is stuck.
    """
    stamp = observed_at or utc_now()
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        attempt = conn.execute("SELECT job_id,state,started_at,claimed_at FROM attempts "
                               "WHERE attempt_id=?", (attempt_id,)).fetchone()
        if attempt is None:
            raise KeyError(attempt_id)
        if attempt["job_id"] != job_id:
            raise ValueError("progress job ID does not match attempt")
        if attempt["state"] not in ("STARTING", "RUNNING", "STALLED_SUSPECTED"):
            raise ValueError("progress snapshots require a live training attempt")
        previous_row = conn.execute(
            "SELECT details_json FROM events WHERE attempt_id=? AND event='RUN_PROGRESS' "
            "ORDER BY event_id DESC LIMIT 1", (attempt_id,),
        ).fetchone()
        previous = json.loads(previous_row[0]) if previous_row else None

        def integer(value: Any) -> int | None:
            return value if isinstance(value, int) and not isinstance(value, bool) else None

        progress_keys = ("round_records", "last_round", "log_bytes", "artifact_count",
                         "artifact_bytes", "artifact_latest_mtime_ns")
        progressed = False
        counter_regression = False
        if previous is None:
            progressed = (integer(observed.get("round_records")) or 0) > 0
        else:
            prior = previous.get("observed", {})
            for key in progress_keys:
                current_value = integer(observed.get(key))
                prior_value = integer(prior.get(key))
                if current_value is not None and prior_value is not None:
                    if current_value > prior_value:
                        progressed = True
                    elif current_value < prior_value:
                        counter_regression = True
        if previous is None:
            last_progress_at = stamp if progressed else (attempt["started_at"] or attempt["claimed_at"])
        elif progressed:
            last_progress_at = stamp
        else:
            last_progress_at = previous.get("last_progress_at") or previous.get("observed_at") or stamp
        try:
            previous_progress = dt.datetime.fromisoformat(last_progress_at)
            current_time = dt.datetime.fromisoformat(stamp)
            no_progress_seconds = max(0.0, (current_time - previous_progress).total_seconds())
        except (TypeError, ValueError):
            no_progress_seconds = 0.0
        details = {
            "expected": expected,
            "observed": observed,
            "progressed": progressed,
            "counter_regression": counter_regression,
            "last_progress_at": last_progress_at,
            "no_progress_seconds": no_progress_seconds,
            "observed_at": stamp,
        }
        _event(conn, "RUN_PROGRESS", job_id=job_id, attempt_id=attempt_id, details=details)
        conn.execute("COMMIT")
        return details
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def import_campaign(db_path: Path, suite_ledgers: Iterable[Path], priority_ledger: Path) -> dict[str, Any]:
    """Import the complete source run set and its verified global order atomically."""
    priority = read_jsonl(Path(priority_ledger))
    order_rows = {row["id"]: row for row in priority}
    if len(order_rows) != len(priority):
        raise ValueError("priority ledger contains duplicate logical IDs")

    jobs: dict[str, dict[str, Any]] = {}
    for ledger_path in map(Path, suite_ledgers):
        for row in read_jsonl(ledger_path):
            if row["id"] in jobs:
                raise ValueError(f"duplicate logical ID across suite ledgers: {row['id']}")
            jobs[row["id"]] = row
    if set(jobs) != set(order_rows):
        raise ValueError("suite ledgers and global priority ledger contain different run sets")

    commits = {row["source_commit"] for row in jobs.values()}
    if len(commits) != 1:
        raise ValueError("suite ledgers mix source revisions")
    commit = next(iter(commits))
    if any(order_rows[key].get("source_commit") != commit for key in jobs):
        raise ValueError("priority ledger source revision differs from suite ledgers")
    for job_id, job in jobs.items():
        order_row = order_rows[job_id]
        if order_row.get("dependencies") != job["dependencies"]:
            raise ValueError(f"priority dependency list differs from source job {job_id}")
        if order_row.get("stage") not in (None, job["stage"]):
            raise ValueError(f"priority stage differs from source job {job_id}")
        if order_row.get("kind") not in (None, job["kind"]):
            raise ValueError(f"priority kind differs from source job {job_id}")

    ordered_ids = [row["id"] for row in sorted(priority, key=lambda row: row["global_order"])]
    if len(set(ordered_ids)) != len(ordered_ids):
        raise ValueError("global priority order contains duplicate IDs")
    seen: set[str] = set()
    for job_id in ordered_ids:
        row = jobs[job_id]
        if not set(row["dependencies"]) <= seen:
            raise ValueError(f"global order is not topological at {row.get('semantic_id', job_id)}")
        seen.add(job_id)

    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        existing = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        if existing:
            meta = dict(conn.execute("SELECT key,value FROM campaign_meta"))
            old_commit = meta.get("source_commit")
            if old_commit != commit:
                attempts = conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
                if attempts:
                    raise ValueError("source revision changed after attempts exist; explicit invalidation is required")
                conn.execute("DELETE FROM jobs")
            else:
                stored = {row["job_id"]: row for row in conn.execute("SELECT * FROM jobs")}
                if set(stored) != set(jobs):
                    raise ValueError("import would change the active logical run set")
                for job_id, job in jobs.items():
                    old = stored[job_id]
                    invariant = (
                        old["semantic_id"] == job.get("semantic_id")
                        and old["suite"] == order_rows[job_id]["suite"]
                        and old["stage"] == job["stage"]
                        and old["kind"] == job["kind"]
                        and old["execution_status"] == order_rows[job_id]["execution_status"]
                        and old["config_hash"] == sha256_json(job["config"])
                        and json.loads(old["dependencies_json"]) == job["dependencies"]
                        and json.loads(old["job_json"]) == job
                        and old["global_order"] == order_rows[job_id]["global_order"]
                    )
                    if not invariant:
                        raise ValueError(f"import changed an existing logical job: {job_id}")
                # ``offline_only`` is a mandatory analysis stage. It is not a
                # training run and must not be held for a pilot release gate.
                # Older control-ledger versions imported it as blocked because
                # they only recognized ``released`` as initially eligible.
                migrated = conn.execute(
                    "UPDATE jobs SET state='PENDING',reason=NULL,updated_at=? "
                    "WHERE execution_status='offline_only' AND state='BLOCKED_DEPENDENCY' "
                    "AND NOT EXISTS (SELECT 1 FROM attempts WHERE attempts.job_id=jobs.job_id)",
                    (utc_now(),),
                ).rowcount
                if migrated:
                    _event(conn, "OFFLINE_ANALYSIS_MADE_ELIGIBLE", details={"jobs": migrated})
                conn.execute("COMMIT")
                return {"jobs": len(jobs), "source_commit": commit, "reused": True}

        stamp = utc_now()
        for job_id in ordered_ids:
            job = jobs[job_id]
            order = order_rows[job_id]
            status = order["execution_status"]
            if status not in ("released", "held_for_review", "runtime_blocked", "offline_only", "out_of_scope"):
                raise ValueError(f"unknown execution status {status!r} for {job_id}")
            initial_state = "PENDING" if status in ("released", "offline_only") else "BLOCKED_DEPENDENCY"
            suite = order["suite"]
            conn.execute(
                "INSERT INTO jobs(job_id,semantic_id,suite,stage,kind,global_order,execution_status,"
                "source_commit,config_hash,config_json,dependencies_json,job_json,state,created_at,updated_at)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (job_id, job.get("semantic_id", job_id), suite, job["stage"], job["kind"],
                 order["global_order"], status, commit, sha256_json(job["config"]),
                 canonical_json(job["config"]), canonical_json(job["dependencies"]),
                 canonical_json(job), initial_state, stamp, stamp),
            )
            _event(conn, "LEDGER_JOB_IMPORTED", job_id=job_id,
                   details={"suite": suite, "global_order": order["global_order"],
                            "execution_status": status})
        for key, value in (
            ("source_commit", commit),
            ("job_count", str(len(jobs))),
            ("priority_sha256", hashlib.sha256(Path(priority_ledger).read_bytes()).hexdigest()),
        ):
            conn.execute("INSERT INTO campaign_meta(key,value) VALUES(?,?) "
                         "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
        conn.execute("COMMIT")
        return {"jobs": len(jobs), "source_commit": commit, "reused": False}
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def _dependencies_verified(conn: sqlite3.Connection, job_id: str) -> list[str]:
    row = conn.execute("SELECT dependencies_json FROM jobs WHERE job_id=?", (job_id,)).fetchone()
    if row is None:
        raise KeyError(job_id)
    deps = json.loads(row[0])
    bad = [dep for dep in deps if conn.execute(
        "SELECT state FROM jobs WHERE job_id=?", (dep,)).fetchone()[0] != "VERIFIED_COMPLETE"]
    if bad:
        raise ValueError("dependencies are not verified: " + ",".join(bad))
    return deps


def ready_jobs(db_path: Path, *, host: str | None = None) -> list[dict[str, Any]]:
    """Return unique, released jobs whose dependencies have verified receipts."""
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM jobs WHERE state IN ('PENDING','READY','RETRY_READY') "
            "AND (execution_status IN ('released','offline_only') OR gate_decision='released') "
            "ORDER BY CASE WHEN state='RETRY_READY' THEN 0 ELSE 1 END,global_order"
        ).fetchall()
        ready: list[dict[str, Any]] = []
        for row in rows:
            if host and not _host_has_suite_affinity(conn, row["suite"], host):
                continue
            if conn.execute("SELECT 1 FROM attempts WHERE job_id=? AND state IN "
                            "('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED','AWAITING_VERIFICATION')",
                            (row["job_id"],)).fetchone():
                continue
            deps = json.loads(row["dependencies_json"])
            if all(conn.execute("SELECT state FROM jobs WHERE job_id=?", (dep,)).fetchone()[0]
                   == "VERIFIED_COMPLETE" for dep in deps):
                ready.append({**dict(row), "config": json.loads(row["config_json"]),
                              "dependencies": deps, "job": json.loads(row["job_json"])})
        return ready
    finally:
        conn.close()


def _host_has_suite_affinity(conn: sqlite3.Connection, suite: str, host: str) -> bool:
    row = conn.execute("SELECT value FROM campaign_meta WHERE key=?", (f"suite_host:{suite}",)).fetchone()
    if row is None or row[0] == host:
        return True
    # Additional execution hosts are allowed only after their suite bundle has
    # been copied and independently verified. The primary suite_host remains
    # immutable and continues to identify the original data/dependency host.
    return conn.execute(
        "SELECT 1 FROM campaign_meta WHERE key=?",
        (f"suite_data_host:{suite}:{host}",),
    ).fetchone() is not None


def suite_host_authorized(conn: sqlite3.Connection, suite: str, host: str) -> bool:
    """Whether primary placement or a verified secondary bundle permits work."""
    return _host_has_suite_affinity(conn, suite, host)


def suite_data_host_attestation(conn: sqlite3.Connection, suite: str, host: str) -> dict[str, Any] | None:
    row = conn.execute("SELECT value FROM campaign_meta WHERE key=?",
                       (f"suite_data_host:{suite}:{host}",)).fetchone()
    return json.loads(row[0]) if row else None


def set_suite_data_host(db_path: Path, suite: str, host: str, *,
                        manifest_sha256: str, receipt_sha256: str) -> None:
    """Authorize a secondary host after exact dataset and receipt verification.

    Hashes are supplied by the coordinator only after comparing the full source
    and destination bundle. Re-registration is idempotent for the same hashes
    and rejected if it would silently change the attested data.
    """
    for label, digest in (("manifest", manifest_sha256), ("receipt", receipt_sha256)):
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
            raise ValueError(f"{label} SHA-256 must contain 64 hexadecimal characters")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM jobs WHERE suite=? LIMIT 1", (suite,)).fetchone() is None:
            raise ValueError(f"unknown suite {suite}")
        primary = conn.execute("SELECT value FROM campaign_meta WHERE key=?",
                               (f"suite_host:{suite}",)).fetchone()
        if primary is None:
            raise ValueError(f"suite {suite} has no primary host placement")
        if primary[0] == host:
            raise ValueError("primary suite host does not need a secondary data attestation")
        key = f"suite_data_host:{suite}:{host}"
        value = canonical_json({"manifest_sha256": manifest_sha256.lower(),
                                "receipt_sha256": receipt_sha256.lower(),
                                "verified_at": utc_now()})
        existing = conn.execute("SELECT value FROM campaign_meta WHERE key=?", (key,)).fetchone()
        if existing is not None:
            previous = json.loads(existing[0])
            if (previous.get("manifest_sha256") != manifest_sha256.lower()
                    or previous.get("receipt_sha256") != receipt_sha256.lower()):
                raise ValueError(f"suite data attestation for {suite} on {host} already differs")
        else:
            conn.execute("INSERT INTO campaign_meta(key,value) VALUES(?,?)", (key, value))
        _event(conn, "SUITE_DATA_HOST_VERIFIED", details={
            "suite": suite, "host": host,
            "manifest_sha256": manifest_sha256.lower(),
            "receipt_sha256": receipt_sha256.lower(),
        })
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def claim_job(db_path: Path, job_id: str, *, host: str, gpu_uuid: str | None = None,
              device_index: int | None = None, command: list[str] | None = None,
              environment: dict[str, Any] | None = None, free_vram_bytes: int | None = None,
              expected_peak_bytes: int = 0, reserved_vram_bytes: int = 0,
              vram_floor_bytes: int = 0, uncertainty_margin_bytes: int = 0,
              attempt_id: str | None = None) -> dict[str, Any]:
    """Atomically claim one job using only current free VRAM and its floor."""
    conn = connect(db_path)
    aid = attempt_id or str(uuid.uuid4())
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        if row is None:
            raise KeyError(job_id)
        if row["execution_status"] not in ("released", "offline_only") and row["gate_decision"] != "released":
            raise ValueError("job has no release decision")
        if row["state"] not in ("PENDING", "READY", "RETRY_READY"):
            raise ValueError(f"job is not claimable from state {row['state']}")
        if not _host_has_suite_affinity(conn, row["suite"], host):
            affinity = conn.execute("SELECT value FROM campaign_meta WHERE key=?",
                                    (f"suite_host:{row['suite']}",)).fetchone()
            assigned = affinity[0] if affinity else "no execution host"
            raise ValueError(f"suite {row['suite']} is assigned to {assigned}, not {host}; "
                             "secondary host requires verified suite data")
        deps = _dependencies_verified(conn, job_id)
        if row["kind"] == "train" and gpu_uuid is None:
            raise ValueError("training attempts require an explicitly assigned GPU UUID")
        if row["kind"] == "train":
            if free_vram_bytes is None:
                raise ValueError("GPU claims require a fresh free-VRAM reading")
            # All new GPU claims use the strict current-only policy. Legacy
            # estimate arguments remain accepted for source compatibility, but
            # are neither read nor used and are recorded as zero.
            if int(free_vram_bytes) <= int(vram_floor_bytes):
                raise ValueError(
                    f"current free-VRAM floor not met: free={free_vram_bytes}, floor={vram_floor_bytes}"
                )
            expected_peak_bytes = 0
            reserved_vram_bytes = 0
            uncertainty_margin_bytes = 0
        if conn.execute("SELECT 1 FROM attempts WHERE job_id=? AND state IN "
                        "('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED','AWAITING_VERIFICATION')",
                        (job_id,)).fetchone():
            raise ValueError("a live attempt already exists")
        attempt_no = conn.execute(
            "SELECT COALESCE(MAX(attempt_no),0)+1 FROM attempts WHERE job_id=?", (job_id,)
        ).fetchone()[0]
        spec = json.loads(row["job_json"])
        actual_command = command if command is not None else spec["command"]
        stamp = utc_now()
        conn.execute(
            "INSERT INTO attempts(attempt_id,job_id,attempt_no,host,gpu_uuid,device_index,state,"
            "command_json,environment_json,reserved_vram_bytes,expected_peak_bytes,"
            "free_vram_at_claim_bytes,claimed_at,heartbeat_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (aid, job_id, attempt_no, host, gpu_uuid, device_index, "CLAIMED",
             canonical_json(actual_command), canonical_json(environment or {}),
             int(reserved_vram_bytes), int(expected_peak_bytes), free_vram_bytes, stamp, stamp),
        )
        conn.execute("UPDATE jobs SET state='CLAIMED',reason=NULL,updated_at=? WHERE job_id=?",
                     (stamp, job_id))
        _event(conn, "ATTEMPT_CLAIMED", job_id=job_id, attempt_id=aid,
               details={"host": host, "gpu_uuid": gpu_uuid, "device_index": device_index,
                        "dependencies": deps, "free_vram_bytes": free_vram_bytes,
                        "expected_peak_bytes": expected_peak_bytes,
                        "reserved_vram_bytes": reserved_vram_bytes,
                        "vram_floor_bytes": vram_floor_bytes,
                        "uncertainty_margin_bytes": uncertainty_margin_bytes,
                        "admission_mode": "current_free_floor" if row["kind"] == "train" else "host_only"})
        conn.execute("COMMIT")
        return {"attempt_id": aid, "attempt_no": attempt_no, "job_id": job_id,
                "host": host, "gpu_uuid": gpu_uuid, "device_index": device_index,
                "command": actual_command}
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def update_vram_reservation(db_path: Path, attempt_id: str, *, visible_process_bytes: int,
                            overrun_margin_bytes: int = 0) -> int:
    """Reconcile a reservation against live memory already reflected in free VRAM."""
    if visible_process_bytes < 0 or overrun_margin_bytes < 0:
        raise ValueError("visible VRAM and margin must be nonnegative")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT job_id,state,expected_peak_bytes FROM attempts WHERE attempt_id=?",
                           (attempt_id,)).fetchone()
        if row is None:
            raise KeyError(attempt_id)
        if row["state"] not in ACTIVE_ATTEMPT_STATES:
            raise ValueError("cannot reserve memory for a terminal attempt")
        expected = int(row["expected_peak_bytes"])
        remaining = max(0, expected - visible_process_bytes)
        if visible_process_bytes > expected:
            remaining = int(overrun_margin_bytes)
        stamp = utc_now()
        conn.execute("UPDATE attempts SET reserved_vram_bytes=?,heartbeat_at=? WHERE attempt_id=?",
                     (remaining, stamp, attempt_id))
        _event(conn, "VRAM_RESERVATION_RECONCILED", job_id=row["job_id"],
               attempt_id=attempt_id,
               details={"expected_peak_bytes": expected,
                        "visible_process_bytes": visible_process_bytes,
                        "remaining_growth_bytes": remaining,
                        "overrun_margin_bytes": overrun_margin_bytes})
        conn.execute("COMMIT")
        return remaining
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def recalibrate_vram_reservation(db_path: Path, attempt_id: str, *,
                                 expected_peak_bytes: int,
                                 visible_process_bytes: int,
                                 overrun_margin_bytes: int = 0) -> int:
    """Rebase a live attempt reservation on the latest measured device profile."""
    if min(expected_peak_bytes, visible_process_bytes, overrun_margin_bytes) < 0:
        raise ValueError("VRAM profile values must be nonnegative")
    if expected_peak_bytes == 0:
        raise ValueError("expected VRAM peak must be positive")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT job_id,state,expected_peak_bytes FROM attempts WHERE attempt_id=?",
            (attempt_id,),
        ).fetchone()
        if row is None:
            raise KeyError(attempt_id)
        if row["state"] not in ("CLAIMED", "STARTING", "RUNNING", "STALLED_SUSPECTED",
                                "AWAITING_VERIFICATION"):
            raise ValueError("cannot recalibrate a terminal attempt")
        old_peak = int(row["expected_peak_bytes"])
        remaining = max(0, expected_peak_bytes - visible_process_bytes)
        if visible_process_bytes > expected_peak_bytes:
            remaining = overrun_margin_bytes
        stamp = utc_now()
        conn.execute(
            "UPDATE attempts SET expected_peak_bytes=?,reserved_vram_bytes=?,heartbeat_at=? "
            "WHERE attempt_id=?",
            (expected_peak_bytes, remaining, stamp, attempt_id),
        )
        _event(conn, "VRAM_PROFILE_RECALIBRATED", job_id=row["job_id"],
               attempt_id=attempt_id,
               details={"previous_peak_bytes": old_peak,
                        "expected_peak_bytes": expected_peak_bytes,
                        "visible_process_bytes": visible_process_bytes,
                        "remaining_growth_bytes": remaining,
                        "overrun_margin_bytes": overrun_margin_bytes})
        conn.execute("COMMIT")
        return remaining
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def update_attempt(db_path: Path, attempt_id: str, state: str, *, pid: int | None = None,
                   session_id: str | None = None, process_start: str | None = None,
                   exit_code: int | None = None, failure_class: str | None = None,
                   root_cause: str | None = None, verification: dict[str, Any] | None = None,
                   artifacts: dict[str, Any] | None = None) -> None:
    if state not in ATTEMPT_STATES:
        raise ValueError(f"unknown attempt state: {state}")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        attempt = conn.execute("SELECT * FROM attempts WHERE attempt_id=?", (attempt_id,)).fetchone()
        if attempt is None:
            raise KeyError(attempt_id)
        current = attempt["state"]
        allowed = {
            "CLAIMED": {"STARTING", "INTERRUPTED", "FAILED"},
            "STARTING": {"RUNNING", "AWAITING_VERIFICATION", "NEEDS_AUDIT", "INTERRUPTED", "FAILED"},
            "RUNNING": {"STALLED_SUSPECTED", "INTERRUPTED", "FAILED", "AWAITING_VERIFICATION"},
            "STALLED_SUSPECTED": {"RUNNING", "INTERRUPTED", "FAILED", "AWAITING_VERIFICATION"},
            "AWAITING_VERIFICATION": {"VERIFIED_COMPLETE", "NEEDS_AUDIT", "FAILED"},
            "NEEDS_AUDIT": {"VERIFIED_COMPLETE", "FAILED"},
            "INTERRUPTED": set(), "FAILED": set(), "VERIFIED_COMPLETE": set(),
        }
        if state != current and state not in allowed.get(current, set()):
            raise ValueError(f"invalid attempt transition {current} -> {state}")
        job_id = attempt["job_id"]
        job = conn.execute("SELECT state FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        if job is None:
            raise KeyError(job_id)
        logical_job_state = job["state"]
        if state == "VERIFIED_COMPLETE":
            _dependencies_verified(conn, job_id)
            if not verification or verification.get("valid") is not True:
                raise ValueError("verified completion requires a positive strict-validator receipt")
            job = conn.execute("SELECT source_commit FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            if verification.get("source_commit") != job["source_commit"]:
                raise ValueError("verification source revision differs from the authoritative job")
        stamp = utc_now()
        fields: dict[str, Any] = {"state": state, "heartbeat_at": stamp}
        for key, value in (("pid", pid), ("session_id", session_id),
                           ("process_start", process_start), ("exit_code", exit_code),
                           ("failure_class", failure_class), ("root_cause", root_cause)):
            if value is not None:
                fields[key] = value
        if verification is not None:
            fields["verification_json"] = canonical_json(verification)
        if artifacts is not None:
            fields["artifacts_json"] = canonical_json(artifacts)
        if state == "RUNNING" and not attempt["started_at"]:
            fields["started_at"] = stamp
        if state in ("INTERRUPTED", "FAILED", "NEEDS_AUDIT", "VERIFIED_COMPLETE"):
            fields["finished_at"] = stamp
        assignments = ",".join(f"{key}=?" for key in fields)
        conn.execute(f"UPDATE attempts SET {assignments} WHERE attempt_id=?",
                     (*fields.values(), attempt_id))
        if state == "VERIFIED_COMPLETE":
            job_state = "VERIFIED_COMPLETE"
        elif state == "FAILED":
            job_state = "FAILED"
        elif state == "INTERRUPTED":
            job_state = "INTERRUPTED"
        elif state == "NEEDS_AUDIT":
            job_state = "NEEDS_AUDIT"
        elif state == "STALLED_SUSPECTED":
            job_state = "STALLED_SUSPECTED"
        else:
            job_state = state
        reason = root_cause if state in ("FAILED", "INTERRUPTED", "NEEDS_AUDIT") else None
        # A coordinator can hold a stale terminal-attempt snapshot while a
        # newer attempt is queued, running, or already verified. Updating that
        # older attempt must not roll the logical job back from the newer state.
        latest = conn.execute(
            "SELECT attempt_id FROM attempts WHERE job_id=? ORDER BY attempt_no DESC LIMIT 1",
            (job_id,),
        ).fetchone()
        stale_terminal = latest is not None and latest["attempt_id"] != attempt_id
        # A delayed terminal update for the same attempt can arrive after an
        # operator/coordinator has diagnosed it and queued a retry. Preserve
        # RETRY_READY (and its diagnosis) unless a strict completion receipt
        # validly upgrades the logical job. The attempt record and event above
        # still retain the late observation for audit.
        queued_retry = logical_job_state == "RETRY_READY"
        if not ((stale_terminal or queued_retry) and state != "VERIFIED_COMPLETE"):
            conn.execute("UPDATE jobs SET state=?,reason=?,updated_at=? WHERE job_id=?",
                         (job_state, reason, stamp, job_id))
        _event(conn, "ATTEMPT_STATE", job_id=job_id, attempt_id=attempt_id,
               details={"previous_state": current, "state": state, "pid": pid,
                        "session_id": session_id, "exit_code": exit_code,
                        "failure_class": failure_class, "root_cause": root_cause,
                        "verification": verification, "artifacts": artifacts})
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def prepare_retry(db_path: Path, job_id: str, *, diagnosis: str,
                  correction: str, evidence: dict[str, Any],
                  allow_user_reauthorized: bool = False) -> None:
    """Queue a diagnosed retry, including an explicitly reauthorized hold.

    ``NOT_ELIGIBLE`` normally remains terminal. It may be reopened only when
    the user explicitly reauthorizes the same logical job and the evidence
    identifies its preserved terminal attempt and the newly authorized target.
    """
    if not diagnosis.strip() or not correction.strip():
        raise ValueError("retry requires a nonempty diagnosis and correction")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT state,reason FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        if row is None:
            raise KeyError(job_id)
        if row["state"] not in ("FAILED", "INTERRUPTED", "NEEDS_AUDIT", "NOT_ELIGIBLE"):
            raise ValueError(f"job is not diagnosed-terminal: {row['state']}")
        if row["state"] == "NOT_ELIGIBLE":
            if not allow_user_reauthorized:
                raise ValueError("NOT_ELIGIBLE retry requires explicit user reauthorization")
            latest = conn.execute(
                "SELECT attempt_id,state,host,device_index FROM attempts "
                "WHERE job_id=? ORDER BY attempt_no DESC LIMIT 1", (job_id,)
            ).fetchone()
            if (not latest or latest["state"] != "INTERRUPTED"
                    or evidence.get("prior_attempt_id") != latest["attempt_id"]
                    or not isinstance(evidence.get("user_reauthorization"), str)
                    or not evidence["user_reauthorization"].strip()
                    or not isinstance(evidence.get("authorized_host"), str)
                    or not evidence["authorized_host"].strip()
                    or not isinstance(evidence.get("authorized_device_index"), int)
                    or isinstance(evidence.get("authorized_device_index"), bool)):
                raise ValueError(
                    "NOT_ELIGIBLE retry requires its latest interrupted attempt and explicit target authorization"
                )
            evidence = {**evidence, "previous_not_eligible_reason": row["reason"]}
        elif allow_user_reauthorized:
            raise ValueError("user reauthorization override applies only to NOT_ELIGIBLE jobs")
        live = conn.execute("SELECT 1 FROM attempts WHERE job_id=? AND state IN "
                            "('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED','AWAITING_VERIFICATION')",
                            (job_id,)).fetchone()
        if live:
            raise ValueError("cannot queue retry while an earlier attempt may still be live")
        stamp = utc_now()
        details = {"diagnosis": diagnosis, "correction": correction, "evidence": evidence}
        conn.execute("UPDATE jobs SET state='RETRY_READY',reason=?,updated_at=? WHERE job_id=?",
                     (canonical_json(details), stamp, job_id))
        _event(conn, "RETRY_DIAGNOSED_AND_QUEUED", job_id=job_id, details=details)
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def record_retry_reuse_evidence(db_path: Path, job_id: str,
                               evidence: dict[str, Any]) -> None:
    """Attach measured verification-only resource evidence to a queued retry."""
    if not isinstance(evidence, dict) or not evidence:
        raise ValueError("retry reuse evidence must be a nonempty object")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT state,reason FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        if row is None:
            raise KeyError(job_id)
        if row["state"] != "RETRY_READY":
            raise ValueError(f"job is not retry-ready: {row['state']}")
        details = json.loads(row["reason"] or "{}")
        if not isinstance(details, dict):
            raise ValueError("retry diagnosis is not a JSON object")
        prior = details.setdefault("evidence", {})
        if not isinstance(prior, dict):
            raise ValueError("retry evidence is not a JSON object")
        prior.update(evidence)
        stamp = utc_now()
        conn.execute("UPDATE jobs SET reason=?,updated_at=? WHERE job_id=?",
                     (canonical_json(details), stamp, job_id))
        _event(conn, "RETRY_REUSE_PROFILED", job_id=job_id,
               details={"evidence": evidence})
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def record_retry_admission_floors(db_path: Path, job_id: str,
                                 floors_by_host: dict[str, int], *,
                                 basis: str) -> None:
    """Preserve measured retry-floor recommendations as diagnostic evidence.

    Dispatch and atomic claims still use only the user-configured device floor.
    """
    if not floors_by_host or not basis.strip():
        raise ValueError("retry admission floors require host values and evidence basis")
    if any(not isinstance(host, str) or not host
           or not isinstance(value, int) or isinstance(value, bool) or value < 0
           for host, value in floors_by_host.items()):
        raise ValueError("retry admission floors must map host names to nonnegative bytes")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT state,reason FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        if row is None:
            raise KeyError(job_id)
        if row["state"] != "RETRY_READY":
            raise ValueError(f"job is not retry-ready: {row['state']}")
        details = json.loads(row["reason"] or "{}")
        if not isinstance(details, dict):
            raise ValueError("retry diagnosis is not a JSON object")
        evidence = details.setdefault("evidence", {})
        if not isinstance(evidence, dict):
            raise ValueError("retry evidence is not a JSON object")
        previous = evidence.setdefault("min_current_free_vram_bytes_by_host", {})
        if not isinstance(previous, dict):
            raise ValueError("retry admission floors are not a JSON object")
        for host, value in floors_by_host.items():
            old = previous.get(host, 0)
            previous[host] = max(int(old) if isinstance(old, int) and not isinstance(old, bool) else 0,
                                 value)
        evidence["admission_floor_basis"] = basis
        stamp = utc_now()
        conn.execute("UPDATE jobs SET reason=?,updated_at=? WHERE job_id=?",
                     (canonical_json(details), stamp, job_id))
        _event(conn, "RETRY_ADMISSION_FLOORS_UPDATED", job_id=job_id,
               details={"floors_by_host": floors_by_host, "basis": basis})
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def release_gate(db_path: Path, job_id: str, decision: str, *, evidence: dict[str, Any]) -> None:
    decision_states = {
        "released": "PENDING",
        "held_failed_gate": "GATE_REJECTED",
        "held_missing_evidence": "NEEDS_AUDIT",
        "runtime_blocked": "NOT_ELIGIBLE",
        "rejected": "GATE_REJECTED",
        "not_eligible": "NOT_ELIGIBLE",
    }
    if decision not in decision_states:
        raise ValueError(f"unsupported gate decision: {decision}")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT execution_status,state FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        if row is None:
            raise KeyError(job_id)
        if row["execution_status"] == "released":
            raise ValueError("mandatory released jobs do not take a pilot gate decision")
        if row["execution_status"] != "held_for_review":
            raise ValueError(f"execution status {row['execution_status']} cannot be released by a pilot gate")
        if conn.execute("SELECT 1 FROM attempts WHERE job_id=?", (job_id,)).fetchone():
            raise ValueError("cannot revise gate after an attempt exists")
        state = decision_states[decision]
        stamp = utc_now()
        conn.execute("UPDATE jobs SET gate_decision=?,state=?,reason=?,updated_at=? WHERE job_id=?",
                     (decision, state, canonical_json(evidence), stamp, job_id))
        _event(conn, "GATE_DECISION", job_id=job_id,
               details={"decision": decision, "evidence": evidence})
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def record_gpu_snapshot(db_path: Path, *, host: str, gpu_uuid: str, device_index: int,
                        name: str, total_bytes: int, used_bytes: int, free_bytes: int,
                        reservations_bytes: int, context: str,
                        process_memory: list[dict[str, Any]] | None = None) -> None:
    if min(total_bytes, used_bytes, free_bytes, reservations_bytes) < 0:
        raise ValueError("GPU snapshot byte values must be nonnegative")
    # A zero total marks an intentionally free-only observation. The fleet
    # admission path does not query total/used GPU memory, so it cannot apply
    # the full-capacity consistency check to those snapshots.
    if total_bytes and used_bytes + free_bytes > total_bytes + 1024 * 1024:
        raise ValueError("GPU snapshot used plus free exceeds total memory")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT INTO gpu_snapshots(observed_at,host,gpu_uuid,device_index,name,"
                     "total_bytes,used_bytes,free_bytes,process_memory_json,campaign_reservations_bytes,context) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                     (utc_now(), host, gpu_uuid, device_index, name, total_bytes, used_bytes,
                      free_bytes, canonical_json(process_memory or []), reservations_bytes, context))
        _event(conn, "GPU_VRAM_SNAPSHOT", details={"host": host, "gpu_uuid": gpu_uuid,
                 "device_index": device_index, "total_bytes": total_bytes,
                 "used_bytes": used_bytes, "free_bytes": free_bytes,
                 "process_memory": process_memory or [],
                 "campaign_reservations_bytes": reservations_bytes, "context": context})
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def record_host_snapshot(db_path: Path, *, host: str, total_ram_bytes: int,
                         available_ram_bytes: int, total_disk_bytes: int,
                         available_disk_bytes: int, cpu_capacity_cores: float | None = None,
                         cpu_busy_core_equivalents: float | None = None,
                         details: dict[str, Any] | None = None) -> None:
    values = (total_ram_bytes, available_ram_bytes, total_disk_bytes, available_disk_bytes)
    if any(value < 0 for value in values):
        raise ValueError("host resource byte values must be nonnegative")
    if available_ram_bytes > total_ram_bytes or available_disk_bytes > total_disk_bytes:
        raise ValueError("available host resources exceed total capacity")
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("INSERT INTO host_snapshots(observed_at,host,total_ram_bytes,available_ram_bytes,"
                     "total_disk_bytes,available_disk_bytes,cpu_capacity_cores,cpu_busy_core_equivalents,details_json) "
                     "VALUES(?,?,?,?,?,?,?,?,?)",
                     (utc_now(), host, total_ram_bytes, available_ram_bytes, total_disk_bytes,
                      available_disk_bytes, cpu_capacity_cores, cpu_busy_core_equivalents,
                      canonical_json(details or {})))
        _event(conn, "HOST_RESOURCE_SNAPSHOT", details={"host": host,
                 "total_ram_bytes": total_ram_bytes, "available_ram_bytes": available_ram_bytes,
                 "total_disk_bytes": total_disk_bytes, "available_disk_bytes": available_disk_bytes,
                 "cpu_capacity_cores": cpu_capacity_cores,
                 "cpu_busy_core_equivalents": cpu_busy_core_equivalents,
                 "details": details or {}})
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def set_suite_host(db_path: Path, suite: str, host: str) -> None:
    """Persist data-affinity placement; one suite's dependencies stay together."""
    conn = connect(db_path)
    try:
        conn.execute("BEGIN IMMEDIATE")
        key = f"suite_host:{suite}"
        current = conn.execute("SELECT value FROM campaign_meta WHERE key=?", (key,)).fetchone()
        if current is not None and current[0] != host:
            raise ValueError(f"suite {suite} is already assigned to {current[0]}; placement is immutable")
        conn.execute("INSERT OR IGNORE INTO campaign_meta(key,value) VALUES(?,?)", (key, host))
        _event(conn, "SUITE_HOST_AFFINITY", details={"suite": suite, "host": host})
        conn.execute("COMMIT")
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def status(db_path: Path) -> dict[str, Any]:
    conn = connect(db_path)
    try:
        jobs = {row["state"]: row["count"] for row in conn.execute(
            "SELECT state,COUNT(*) count FROM jobs GROUP BY state")}
        attempts = {row["state"]: row["count"] for row in conn.execute(
            "SELECT state,COUNT(*) count FROM attempts GROUP BY state")}
        return {
            "total_jobs": conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
            "jobs_by_state": jobs,
            "attempts_by_state": attempts,
            "live_attempts": conn.execute(
                "SELECT COUNT(*) FROM attempts WHERE state IN "
                "('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED','AWAITING_VERIFICATION')"
            ).fetchone()[0],
            "source_commit": (conn.execute("SELECT value FROM campaign_meta WHERE key='source_commit'").fetchone() or [None])[0],
        }
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path.home() / ".local/state/fedqcl/incremental-fcl/fleet.sqlite3")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("init")
    imp = sub.add_parser("import")
    imp.add_argument("--priority", type=Path, required=True)
    imp.add_argument("ledgers", nargs="+", type=Path)
    q = sub.add_parser("ready")
    q.add_argument("--host")
    q = sub.add_parser("status")
    args = parser.parse_args()
    initialize(args.db)
    if args.action == "import":
        print(json.dumps(import_campaign(args.db, args.ledgers, args.priority), sort_keys=True))
    elif args.action == "ready":
        print(json.dumps(ready_jobs(args.db, host=args.host), sort_keys=True))
    elif args.action == "status":
        print(json.dumps(status(args.db), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
