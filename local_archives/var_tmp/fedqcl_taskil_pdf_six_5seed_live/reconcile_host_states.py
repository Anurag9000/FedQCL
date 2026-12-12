#!/usr/bin/env python3
"""Merge host-owned runtime states into the campaign's authoritative ledger."""
from __future__ import annotations

import argparse
import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
MASTER = HERE / "campaign_state.json"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host-state", action="append", default=[], metavar="HOST=PATH", required=True)
    args = parser.parse_args()
    master = json.loads(MASTER.read_text())
    job_hosts = {json.loads(line)["id"]: json.loads(line).get("execution_host")
                 for line in (HERE / "job_ledger.jsonl").read_text().splitlines() if line.strip()}
    conflicts = []
    merged = []
    for value in args.host_state:
        host, sep, raw_path = value.partition("=")
        if not sep:
            raise ValueError("--host-state must be HOST=PATH")
        remote = json.loads(Path(raw_path).read_text())
        if remote.get("ledger") is None:
            raise ValueError(f"state for {host} has no ledger identity")
        for job_id, row in remote.get("jobs", {}).items():
            current = master["jobs"].get(job_id)
            if current is None or job_hosts.get(job_id) != host:
                continue
            old_state = current.get("state")
            new_state = row.get("state", old_state)
            if old_state in ("VERIFIED_COMPLETE",) and new_state != old_state:
                conflicts.append({"job_id": job_id, "old": old_state, "new": new_state})
                continue
            master["jobs"][job_id] = {**current, **row, "host": host,
                                      "physical_host": remote.get("host")}
            merged.append(job_id)
        master.setdefault("host_states", {})[host] = {
            "source_state_file": str(raw_path),
            "updated_at": remote.get("updated_at"),
            "mode": remote.get("mode"),
            "status": remote.get("status"),
            "training_total": remote.get("training_total"),
            "active_count": remote.get("active_count"),
            "pending_training": remote.get("pending_training"),
        }
    counts = Counter(row.get("state", "PENDING") for row in master["jobs"].values())
    master["reconciled_at"] = datetime.now(timezone.utc).isoformat()
    master["reconciled_counts"] = dict(sorted(counts.items()))
    tmp = MASTER.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(master, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, MASTER)
    print(json.dumps({"merged_job_records": len(set(merged)), "counts": master["reconciled_counts"],
                      "state_conflicts": conflicts, "master": str(MASTER)}, indent=2))


if __name__ == "__main__":
    main()
