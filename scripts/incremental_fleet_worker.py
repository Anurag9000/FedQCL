#!/usr/bin/env python3
"""Execute and strictly verify one claimed incremental-campaign job.

The fleet coordinator owns global claims. This host-local worker resolves the
logical ID in a ledger built on the current checkout, runs only that job, and
emits durable heartbeat and terminal receipts without opening a GPU telemetry
query. GPU admission is performed by the coordinator before this worker starts.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import shlex
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from jsonl_io import read_jsonl  # noqa: E402
from run_campaign import artifact_digests, valid  # noqa: E402


ORCHESTRATION_ONLY_FILES = {
    "docs/CONTINUOUS_MULTI_HOST_CAMPAIGN_GOAL.md",
    "docs/FEDQCL_GPU_CAMPAIGN_RUNBOOK.md",
    "docs/MULTI_HOST_INCREMENTAL_CAMPAIGN_GOAL_LEDGER.md",
    "docs/h100-checkpoint-resume-evidence-20261224.json",
    "docs/h100-gpu1-verified-transfer-manifest-20261224.json",
    "docs/h100-gpu1-verified-transfer-receipt-20261224.json",
    "docs/h100-verified-non-gpu1-transfer-manifest-20261224.json",
    "docs/l40-interrupted-rerun-transfer-manifest-20261224.json",
    "docs/mtech-verified-transfer-manifest-20261224.json",
    "docs/v100-verified-transfer-manifest-20261224.json",
    "scripts/incremental_fleet_coordinator.py",
    "scripts/incremental_fleet_ledger.py",
    "scripts/incremental_fleet_worker.py",
    "scripts/run_campaign.py",
    "scripts/build_signal_operator_tick_campaign.py",
    "scripts/build_incremental_campaign.py",
    "scripts/run_all_incremental_campaigns.py",
    "tests/test_incremental_fleet_coordinator.py",
    "tests/test_incremental_fleet_ledger.py",
    "tests/test_incremental_fleet_worker.py",
    "tests/test_comparison_axis.py",
    "tests/test_task_il.py",
    "tests/test_task_il_joint.py",
    "tests/test_research_expansion.py",
    "experiments/incremental_campaign_global_priority.jsonl",
    "experiments/incremental_campaign_released.jsonl",
    "experiments/signal_operator_tick_2938_m123.jsonl.gz",
    "experiments/class_incremental_signal_operator_2938_m123.jsonl.gz",
    "experiments/domain_permuted_cifar100_signal_operator_2938_m123.jsonl.gz",
    "experiments/domain_permuted_cifar100_signal_operator_2938_m123.summary.json",
    "experiments/domain_rotated_cifar100_signal_operator_2938_m123.jsonl.gz",
    "experiments/domain_rotated_cifar100_signal_operator_2938_m123.summary.json",
    "experiments/class_incremental_signal_operator_2938_m123.summary.json",
    "experiments/signal_operator_tick_2938_m123.summary.json",
}

_TRAIN_ENTRYPOINT_BOOTSTRAP = (
    "import os,runpy,sys,torch;"
    "n=int(os.environ['FEDQCL_WORKER_CPU_THREADS']);"
    "torch.set_num_threads(n);torch.set_num_interop_threads(n);"
    "target=sys.argv.pop(1);sys.argv[0]=target;"
    "runpy.run_path(target,run_name='__main__')"
)


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def atomic_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".tmp-{os.getpid()}")
    temporary.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    os.replace(temporary, path)


def find_job(ledger: Path, job_id: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    jobs = read_jsonl(ledger)
    matches = [job for job in jobs if job.get("id") == job_id]
    if len(matches) != 1:
        raise ValueError(f"expected one job {job_id}, found {len(matches)}")
    return jobs, matches[0]


def canonical_job_sha256(job: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(
        job, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()).hexdigest()


def verify_revision_identity(job: dict[str, Any], campaign_source_commit: str,
                             runtime_commit: str) -> str:
    """Pin scientific source separately from control-plane additions."""
    if job.get("source_commit") != campaign_source_commit:
        raise ValueError("job source revision differs from the pinned campaign source")
    current = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if current != runtime_commit:
        raise ValueError("worker checkout differs from the pinned runtime revision")
    ancestor = subprocess.run(
        ["git", "merge-base", "--is-ancestor", campaign_source_commit, runtime_commit],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
    )
    if ancestor.returncode != 0:
        raise ValueError("campaign source revision is not an ancestor of the runtime revision")
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", campaign_source_commit, runtime_commit],
        cwd=ROOT, text=True,
    ).splitlines()
    unexpected = sorted(set(changed) - ORCHESTRATION_ONLY_FILES)
    if unexpected:
        raise ValueError("runtime revision changes experiment files: " + ", ".join(unexpected))
    return current


def ensure_dependencies(jobs: list[dict[str, Any]], job: dict[str, Any], *,
                        manifest_path: Path | None = None,
                        manifest_sha256: str | None = None,
                        campaign_source_commit: str | None = None) -> dict[str, dict[str, str]]:
    by_id = {item["id"]: item for item in jobs}
    receipts: dict[str, dict[str, str]] = {}
    if manifest_path is not None:
        raw = manifest_path.read_bytes()
        if not manifest_sha256 or hashlib.sha256(raw).hexdigest() != manifest_sha256:
            raise ValueError("central dependency manifest checksum mismatch")
        manifest = json.loads(raw)
        if (manifest.get("schema") != 1 or manifest.get("job_id") != job["id"]
                or manifest.get("source_commit") != campaign_source_commit):
            raise ValueError("central dependency manifest identity mismatch")
        items = manifest.get("dependencies")
        if not isinstance(items, dict) or set(items) != set(job["dependencies"]):
            raise ValueError("central dependency manifest set differs from the logical job")
        for dependency_id in job["dependencies"]:
            dependency = by_id.get(dependency_id)
            item = items.get(dependency_id)
            if dependency is None or not isinstance(item, dict):
                raise ValueError(f"central dependency manifest is missing {dependency_id}")
            if item.get("job_sha256") != canonical_job_sha256(dependency):
                raise ValueError(f"central dependency job identity differs for {dependency_id}")
            digests = item.get("artifact_sha256")
            expected = dependency.get("artifacts", [])
            if (not isinstance(digests, dict) or set(digests) != set(expected)
                    or any(not isinstance(value, str) or len(value) != 64
                           or any(ch not in "0123456789abcdef" for ch in value)
                           for value in digests.values())):
                raise ValueError(f"central dependency artifact set is invalid for {dependency_id}")
            receipts[dependency_id] = digests
        return receipts
    for dependency_id in job["dependencies"]:
        dependency = by_id.get(dependency_id)
        if dependency is None or not valid(dependency):
            raise ValueError(f"dependency is missing or fails strict validation: {dependency_id}")
        receipts[dependency_id] = artifact_digests(dependency)
    return receipts


def status_path(ledger: Path) -> Path:
    return ledger.with_suffix(".status.json")


def write_local_status(ledger: Path, job: dict[str, Any], *, exit_code: int,
                       digests: dict[str, str], dependencies: dict[str, dict[str, str]],
                       device: str, gpu_id: str | None, attempt_id: str) -> None:
    path = status_path(ledger)
    lock_path = path.with_name(path.name + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            state = json.loads(path.read_text()) if path.exists() else {}
            state[job["id"]] = {
                "status": "completed", "exit_code": exit_code,
                "artifact_sha256": digests,
                "dependency_artifacts": dependencies,
                "device": device, "device_slot": gpu_id,
                "fleet_attempt_id": attempt_id, "completed_at": now(),
            }
            atomic_json(path, state)
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def archive_incomplete_output(job: dict[str, Any], attempt_id: str) -> str | None:
    output = Path(job["artifacts"][0]).parent
    if not output.exists():
        return None
    # A strict-valid output is reusable and must never be moved or replaced.
    if valid(job):
        return None
    archive_root = output.parent / ".incremental_fleet_attempt_archive"
    archive_root.mkdir(parents=True, exist_ok=True)
    if job["kind"] == "validate":
        # A validation receipt lives beside the dataset it validates. Preserve
        # only a stale receipt; moving the directory would remove its inputs.
        moved = []
        destination = archive_root / f"validation-{attempt_id}"
        destination.mkdir(parents=True, exist_ok=False)
        for item in map(Path, job["artifacts"]):
            if item.exists():
                archived_file = destination / item.name
                item.rename(archived_file)
                moved.append(str(archived_file))
        if not moved:
            destination.rmdir()
            return None
        return str(destination)
    destination = archive_root / f"{output.name}-{attempt_id}"
    if destination.exists():
        raise FileExistsError(destination)
    output.rename(destination)
    return str(destination)


def child_execution_env(base: dict[str, str] | None = None) -> dict[str, str]:
    """Bound CPU thread pools in each isolated campaign worker.

    PyTorch otherwise sizes several pools from the host's full CPU count for
    every worker process. A multi-run GPU host can then create thousands of
    runnable threads even though all model work shares one device.
    """
    env = dict(os.environ if base is None else base)
    env.update({
        "FEDQCL_WORKER_CPU_THREADS": "1",
        "OMP_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "NUMEXPR_NUM_THREADS": "1",
    })
    return env


def child_execution_command(command: list[str], kind: str) -> list[str]:
    """Set PyTorch's intra/inter-op limits before the training entrypoint loads."""
    if kind != "train" or len(command) < 2:
        return list(command)
    return [command[0], "-c", _TRAIN_ENTRYPOINT_BOOTSTRAP, *command[1:]]


def run_one(ledger: Path, job_id: str, attempt_id: str, *, gpu_id: str,
            campaign_source_commit: str, runtime_commit: str,
            expected_job_sha256: str,
            dependency_manifest: Path | None = None,
            dependency_manifest_sha256: str | None = None,
            reuse_only: bool = False,
            resume_checkpoint: bool = False,
            heartbeat_seconds: float = 15.0) -> int:
    ledger = ledger.resolve()
    jobs, job = find_job(ledger, job_id)
    actual_job_sha256 = canonical_job_sha256(job)
    if actual_job_sha256 != expected_job_sha256:
        raise ValueError("remote job row differs from the fleet ledger claim")
    commit = verify_revision_identity(job, campaign_source_commit, runtime_commit)
    dependency_digests = ensure_dependencies(
        jobs, job, manifest_path=dependency_manifest,
        manifest_sha256=dependency_manifest_sha256,
        campaign_source_commit=campaign_source_commit,
    )
    attempt_dir = ROOT / "research_results" / ".incremental_fleet" / "attempts" / attempt_id
    attempt_dir.mkdir(parents=True, exist_ok=False)
    log_path = attempt_dir / "worker.log"
    heartbeat_path = attempt_dir / "heartbeat.json"
    receipt_path = attempt_dir / "terminal_receipt.json"
    device = ("cpu-reuse" if reuse_only else
              ("cuda" if job["kind"] == "train" else "cpu-control"))
    archive = None

    if valid(job):
        digests = artifact_digests(job)
        write_local_status(ledger, job, exit_code=0, digests=digests,
                           dependencies=dependency_digests, device=device,
                           gpu_id=None if reuse_only else gpu_id, attempt_id=attempt_id)
        receipt = {
            "schema": 1, "job_id": job_id, "attempt_id": attempt_id,
            "host": socket.gethostname(), "source_commit": campaign_source_commit,
            "runtime_commit": commit,
            "config_sha256": hashlib.sha256(json.dumps(
                job["config"], sort_keys=True, separators=(",", ":"), allow_nan=False
            ).encode()).hexdigest(),
            "exit_code": 0, "valid": True, "reused_existing_valid_artifact": True,
            "artifacts_sha256": digests, "dependency_artifacts_sha256": dependency_digests,
            "verified_at": now(),
        }
        atomic_json(receipt_path, receipt)
        atomic_json(heartbeat_path, {"state": "VERIFIED_COMPLETE", "updated_at": now()})
        return 0

    if reuse_only:
        # A low-memory retry may only reissue a receipt for existing artifacts
        # that were strict-validated before dispatch. Fail closed if they no
        # longer validate instead of starting training under a smaller RAM
        # reservation.
        raise ValueError("reuse-only attempt refuses to retrain invalid existing artifacts")

    command = list(job["command"])
    resume_checkpoint_used = False
    if resume_checkpoint and job["kind"] == "train":
        try:
            output = Path(command[command.index("--sync-output") + 1])
            checkpoint = output / "checkpoint.pt"
            if "--sync-checkpoint" in command and checkpoint.is_file() and checkpoint.stat().st_size > 0:
                command.append("--sync-resume")
                resume_checkpoint_used = True
        except (ValueError, IndexError):
            pass
    archive = None if resume_checkpoint_used else archive_incomplete_output(job, attempt_id)
    if device == "cuda":
        command += ["-dev", "cuda", "-did", str(gpu_id)]
    if not command:
        raise ValueError("job command is empty")
    executable = Path(command[0])
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise FileNotFoundError(f"ledger runtime is unavailable or not executable: {command[0]}")
    cwd = ROOT / "system" if job["kind"] in ("train", "calibration") else ROOT
    launch = now()
    execution_command = child_execution_command(command, job["kind"])
    heartbeat = {"state": "STARTING", "job_id": job_id, "attempt_id": attempt_id,
                 "host": socket.gethostname(), "source_commit": campaign_source_commit,
                 "runtime_commit": commit, "pid": os.getpid(), "command": command,
                 "cwd": str(cwd), "device": device, "gpu_id": str(gpu_id),
                 "started_at": launch, "updated_at": launch, "log": str(log_path),
                 "execution_command": execution_command,
                 "archived_output": archive,
                 "resume_checkpoint_used": resume_checkpoint_used}
    atomic_json(heartbeat_path, heartbeat)
    last_write = time.monotonic()
    with log_path.open("ab", buffering=0) as log:
        log.write(("\nSTART " + launch + "\nCOMMAND " + shlex.join(execution_command) +
                   "\nCWD " + str(cwd) + "\n").encode())
        process = subprocess.Popen(execution_command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                   env=child_execution_env())
        heartbeat["child_pid"] = process.pid
        heartbeat["state"] = "RUNNING"
        atomic_json(heartbeat_path, heartbeat)
        while True:
            rc = process.poll()
            if rc is not None:
                break
            if time.monotonic() - last_write >= heartbeat_seconds:
                heartbeat["updated_at"] = now()
                heartbeat["log_bytes"] = log_path.stat().st_size
                atomic_json(heartbeat_path, heartbeat)
                last_write = time.monotonic()
            time.sleep(min(2.0, heartbeat_seconds / 3.0))
    strict_valid = rc == 0 and valid(job)
    digests = artifact_digests(job) if strict_valid else {}
    if strict_valid:
        write_local_status(ledger, job, exit_code=rc, digests=digests,
                           dependencies=dependency_digests, device=device,
                           gpu_id=gpu_id, attempt_id=attempt_id)
    receipt = {
        "schema": 1, "job_id": job_id, "attempt_id": attempt_id,
        "host": socket.gethostname(), "source_commit": campaign_source_commit,
        "runtime_commit": commit,
        "config_sha256": hashlib.sha256(json.dumps(
            job["config"], sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()).hexdigest(),
        "command": command, "cwd": str(cwd), "exit_code": rc,
        "valid": strict_valid, "reused_existing_valid_artifact": False,
        "artifacts_sha256": digests, "dependency_artifacts_sha256": dependency_digests,
        "archived_output": archive, "log": str(log_path), "verified_at": now(),
    }
    atomic_json(receipt_path, receipt)
    heartbeat.update(state="VERIFIED_COMPLETE" if strict_valid else "NEEDS_AUDIT",
                     exit_code=rc, strict_valid=strict_valid, updated_at=now())
    atomic_json(heartbeat_path, heartbeat)
    return 0 if strict_valid else (rc if rc else 65)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--job-id", required=True)
    parser.add_argument("--attempt-id", required=True)
    parser.add_argument("--campaign-source-commit", required=True)
    parser.add_argument("--runtime-commit", required=True)
    parser.add_argument("--expected-job-sha256", required=True)
    parser.add_argument("--dependency-manifest", type=Path)
    parser.add_argument("--dependency-manifest-sha256")
    parser.add_argument("--gpu-id", default="0")
    parser.add_argument("--reuse-only", action="store_true",
                        help="verify and receipt an existing valid result; never retrain")
    parser.add_argument("--resume-checkpoint", action="store_true",
                        help="resume a retry from an existing compatible per-round checkpoint")
    args = parser.parse_args()
    return run_one(args.ledger, args.job_id, args.attempt_id, gpu_id=args.gpu_id,
                   campaign_source_commit=args.campaign_source_commit,
                       runtime_commit=args.runtime_commit,
                       expected_job_sha256=args.expected_job_sha256,
                       dependency_manifest=args.dependency_manifest,
                       dependency_manifest_sha256=args.dependency_manifest_sha256,
                       reuse_only=args.reuse_only,
                       resume_checkpoint=args.resume_checkpoint)


if __name__ == "__main__":
    raise SystemExit(main())
