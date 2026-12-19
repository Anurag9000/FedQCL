#!/usr/bin/env python3
"""Preflight and execute/resume the 2,938 x M1/M2/M3 signal/operator campaign."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from build_signal_operator_tick_campaign import SETTING, build

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ledger", type=Path, help="use a ledger built on this checkout")
    p.add_argument("--execute", action="store_true", help="run shared data, controls, then the pilot")
    p.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    p.add_argument("--gpu-ids", default="0", help="comma-separated exclusive GPU IDs")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--retry-failed", action="store_true")
    a = p.parse_args()
    current_commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    setting_hash = hashlib.sha256(SETTING.read_bytes()).hexdigest()
    ledger = (a.ledger or ROOT / "research_results" / "tick-campaign-ledgers" /
              f"{current_commit[:12]}-{setting_hash[:12]}" / "job_ledger.jsonl").resolve()
    if a.ledger is None and not ledger.exists():
        build(ledger)
    jobs = [json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]
    training = [j for j in jobs if j["kind"] == "train" and "comparison_tick_id" in j["config"]]
    controls = [j for j in jobs if j["stage"] == "controls"]
    pilot = [j for j in jobs if j["stage"] == "pilot"]
    blocked = [j for j in training if not j["config"].get("runtime_compatible")]
    bad_shape = len(training) != 8814 or len({j["config"]["experiment_id"] for j in training}) != 8814
    tick_pairs = {j["config"].get("comparison_tick_id") for j in training}
    method_counts = {m: sum(j["config"].get("mechanism") == m for j in training) for m in ("M1", "M2", "M3")}
    audit_file = ROOT / "output/audit/independent_valid_pair_ledger.csv"
    audit_hash = hashlib.sha256(audit_file.read_bytes()).hexdigest()
    stale_source = any(j.get("source_commit") != current_commit for j in jobs)
    stale_audit = any(j["config"].get("audit_source_sha256") != audit_hash for j in training)
    stale_stream = any(j["config"].get("stream_spec_sha256") != setting_hash for j in jobs)
    bad_shape = bad_shape or len(tick_pairs) != 2938 or method_counts != {"M1": 2938, "M2": 2938, "M3": 2938}
    bad_shape |= ([(j["config"]["policy"], j["config"]["k"]) for j in controls]
                  != [("random", 3), ("oldest", 3), ("full", 5)] or len(pilot) != 30
                  or any(j["dependencies"] != [c["id"] for c in controls] for j in pilot))
    print(json.dumps({"ledger": str(ledger), "training_jobs": len(training),
                      "runtime_blocked_jobs": len(blocked),
                      "blocked_pairs": len({j["config"]["comparison_tick_id"] for j in blocked}),
                      "data_jobs": sum(j["kind"] in ("generate", "validate") for j in jobs),
                      "unique_tick_pairs": len(tick_pairs), "jobs_by_mechanism": method_counts,
                      "control_jobs": len(controls), "pilot_jobs": len(pilot),
                      "shape_valid": not bad_shape, "source_commit_current": not stale_source,
                      "audit_file_current": not stale_audit, "stream_spec_current": not stale_stream,
                      "execution_requested": a.execute}, indent=2))
    if bad_shape:
        raise SystemExit("ledger must contain 8,814 unique M1/M2/M3 train jobs")
    if stale_source or stale_audit or stale_stream:
        raise SystemExit("ledger provenance is stale; regenerate it from the current source, audit, and stream spec")
    pilot_blocked = [j for j in pilot if not j["config"].get("runtime_compatible")]
    if pilot_blocked:
        by_reason = {}
        for j in pilot_blocked:
            reason = j["config"].get("runtime_block_reason", "unspecified")
            by_reason[reason] = by_reason.get(reason, 0) + 1
        print(json.dumps({"blocked_reason_counts": by_reason}, indent=2))
        raise SystemExit("preflight failed: pilot contains unregistered comparison dispatches")
    if not a.execute:
        print("Preflight passed for the 3 controls and 30 pilot jobs.")
        return 0
    if a.workers < 1:
        raise SystemExit("--workers must be positive")
    cmd = [sys.executable, str(ROOT / "scripts/run_campaign.py"), "--ledger", str(ledger),
           "--stage", "pilot", "--resume", "--device", a.device, "--gpu-ids", a.gpu_ids,
           "--workers", str(a.workers)]
    if a.retry_failed:
        cmd.append("--retry-failed")
    return subprocess.call(cmd, cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
