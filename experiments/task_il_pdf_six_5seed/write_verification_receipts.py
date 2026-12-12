#!/usr/bin/env python3
"""Recheck completed host outputs and write portable verification receipts."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from run_campaign import valid


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def schedule_round_count(schedule):
    """Read the declared count used by Task-IL schedules (or legacy round lists)."""
    value = schedule.get("rounds")
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, list):
        return len(value)
    selected = schedule.get("selected")
    return len(selected) if isinstance(selected, list) else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--strict", action="store_true", help="fail if a VERIFIED_COMPLETE job no longer validates")
    args = parser.parse_args()
    state = json.loads(args.state.read_text())
    jobs = [json.loads(line) for line in args.ledger.read_text().splitlines() if line.strip()]
    completed = 0
    invalid = []
    for job in jobs:
        if job.get("kind") != "train":
            continue
        status = state.get("jobs", {}).get(job["id"], {}).get("state")
        if status != "VERIFIED_COMPLETE":
            continue
        if not valid(job):
            invalid.append(job["id"])
            continue
        output = Path(job["artifacts"][0]).parent
        config = json.loads((output / "config.json").read_text())
        schedule = json.loads((output / "schedule.json").read_text())
        artifacts = {Path(path).name: sha256(path) for path in job["artifacts"]}
        schedule_fingerprint = hashlib.sha256(json.dumps(
            schedule, sort_keys=True, separators=(",", ":")
        ).encode()).hexdigest()
        receipt = {
            "schema": 1,
            "passed": True,
            "validator": "scripts/run_campaign.py::valid",
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "job_id": job["id"],
            "experiment_id": job["config"]["experiment_id"],
            "seed": int(job["config"]["seed"]),
            "source_commit": job["source_commit"],
            "evaluation_split": config.get("split"),
            "dataset_manifest_id": config.get("dataset_manifest_id"),
            "schedule_sha256": schedule_fingerprint,
            "schedule_file_sha256": sha256(output / "schedule.json"),
            "expected_schedule_sha256": job["config"].get("schedule_sha256"),
            "rounds": schedule_round_count(schedule),
            "artifact_sha256": artifacts,
        }
        if receipt["schedule_sha256"] != receipt["expected_schedule_sha256"]:
            raise ValueError(f"schedule fingerprint mismatch for {job['id']}")
        if receipt["rounds"] != job["config"].get("rounds"):
            raise ValueError(f"schedule round count mismatch for {job['id']}")
        dest = output / "verification_receipt.json"
        tmp = dest.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
        os.replace(tmp, dest)
        completed += 1
    if invalid and args.strict:
        raise SystemExit("previously verified outputs no longer pass validation: " + ", ".join(invalid))
    print(json.dumps({"receipts_written": completed, "invalid_verified_outputs": invalid,
                      "state_file": str(args.state)}, indent=2))


if __name__ == "__main__":
    main()
