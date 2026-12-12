#!/usr/bin/env python3
"""Reassign only never-started runs while preserving all running attempts."""
from __future__ import annotations

import argparse
import json
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOSTS = {
    "mtech": ("/home/anurag24092/Projects/FedQCL_Task", "/home/anurag24092/.venvs/fedqcl-sync-py312/bin/python"),
    "v100": ("/home/anurag24092/Projects/FedQCL_Task", "/home/anurag24092/.venvs/fedqcl-taskil-py312/bin/python"),
    "h100": ("/home/rl-group4/Projects/FedQCL_Task", "/home/rl-group4/.venvs/fedqcl-sync-py312/bin/python"),
}


def rows(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def dump(path, values):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in values))
    tmp.replace(path)


def atomic_json(path, value):
    path = Path(path)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")
    tmp.replace(path)


def closure(job_ids, by_id):
    keep = set(job_ids)
    todo = list(keep)
    while todo:
        for dep in by_id[todo.pop()]["dependencies"]:
            if dep not in keep:
                keep.add(dep)
                todo.append(dep)
    return keep


def map_paths(value, source, destination, python):
    if isinstance(value, str):
        value = value.replace(source, destination)
        return python if value == "__CAMPAIGN_PYTHON__" else value
    if isinstance(value, list):
        return [map_paths(x, source, destination, python) for x in value]
    if isinstance(value, dict):
        return {k: map_paths(v, source, destination, python) for k, v in value.items()}
    return value


def host_ledger(all_rows, host, gpu_assignments):
    root, python = HOSTS[host]
    own = [r for r in all_rows if r.get("execution_host") == host and r["kind"] == "train"]
    wanted = closure([r["id"] for r in own], {r["id"]: r for r in all_rows})
    out = []
    for row in all_rows:
        if row["id"] not in wanted:
            continue
        row = map_paths(json.loads(json.dumps(row)), str(ROOT), root, python)
        row["execution_host"] = host
        if row["kind"] == "train":
            row["gpu_index"] = gpu_assignments[row["id"]]
        out.append(row)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true")
    p.add_argument("--source", default="v100")
    p.add_argument("--target", default="h100")
    p.add_argument("--experiments", nargs="+", default=["E05-01", "E05-02", "E05-03", "E05-04"])
    p.add_argument("--run-ids", nargs="*", default=None,
                   help="optional exact pending run IDs; otherwise move all selected experiments")
    p.add_argument("--exclude-run-ids", nargs="*", default=[])
    a = p.parse_args()
    if a.source not in HOSTS or a.target not in HOSTS or a.source == a.target:
        raise SystemExit("unsupported source/target")
    master_path = HERE / "campaign_state.json"
    master = json.loads(master_path.read_text())
    canonical = rows(HERE / "job_ledger.jsonl")
    by_id = {r["id"]: r for r in canonical}
    moving = [r for r in canonical if r["kind"] == "train"
              and r.get("execution_host") == a.source
              and r["id"] not in set(a.exclude_run_ids)
              and ((r["id"] in set(a.run_ids)) if a.run_ids is not None
                   else r["config"]["experiment_id"] in set(a.experiments))]
    moving_ids = {r["id"] for r in moving}
    if not moving:
        raise SystemExit("no matching source runs")
    bad = [jid for jid in moving_ids if master["jobs"].get(jid, {}).get("state") != "PENDING"]
    if bad:
        raise SystemExit("refusing to migrate non-pending runs: " + ", ".join(sorted(bad)))

    # Preserve the target host's current GPU placement and place new work on
    # the device with the least projected configured training work.
    loads = defaultdict(int)
    assignments = {}
    for row in canonical:
        if row["kind"] == "train":
            assignments[row["id"]] = str(row.get("gpu_index", "0"))
        if row["kind"] == "train" and row.get("execution_host") == a.target:
            gpu = str(row.get("gpu_index", "0"))
            assignments[row["id"]] = gpu
            loads[gpu] += int(row["config"].get("local_training_rounds", 1)) * int(row["config"].get("clients", 1))
    for row in sorted(moving, key=lambda r: (-int(r["config"].get("local_training_rounds", 1))
                                               * int(r["config"].get("clients", 1)), r["id"])):
        gpu = min(("0", "1"), key=lambda g: (loads[g], g)) if a.target == "h100" else "0"
        row["execution_host"] = a.target
        row["gpu_index"] = gpu
        assignments[row["id"]] = gpu
        loads[gpu] += int(row["config"].get("local_training_rounds", 1)) * int(row["config"].get("clients", 1))

    # Rebuild source and target dependency closures from the canonical ledger.
    hrows = {host: host_ledger(canonical, host, assignments)
             for host in (a.source, a.target)}
    counts = {host: {kind: sum(r["kind"] == kind for r in values)
                     for kind in ("train", "generate", "validate")}
              for host, values in hrows.items()}
    report = {"source": a.source, "target": a.target, "experiments": a.experiments,
              "moved_runs": sorted(moving_ids), "moved_count": len(moving_ids),
              "target_gpu_assignments": {g: sum(1 for r in moving if assignments[r["id"]] == g)
                                         for g in ("0", "1")},
              "new_host_ledger_counts": counts, "applied": a.apply,
              "created_at": datetime.now(timezone.utc).isoformat()}
    if not a.apply:
        print(json.dumps(report, indent=2))
        return

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for path in (HERE / "job_ledger.jsonl", master_path,
                 HERE / "runtime" / a.source / "job_ledger.jsonl",
                 HERE / "runtime" / a.target / "job_ledger.jsonl",
                 HERE / "runtime" / a.source / "live_state.json",
                 HERE / "runtime" / a.target / "live_state.json"):
        if path.exists():
            shutil.copy2(path, path.with_suffix(path.suffix + f".pre-migration-{stamp}"))

    dump(HERE / "job_ledger.jsonl", canonical)
    for host, values in hrows.items():
        dump(HERE / "runtime" / host / "job_ledger.jsonl", values)
        for gpu in (("0", "1") if host == "h100" else ("0",)):
            bucket = [r for r in values if r["kind"] != "train" or str(r.get("gpu_index", "0")) == gpu]
            dump(HERE / "runtime" / host / f"gpu{gpu}" / "job_ledger.jsonl", bucket)

    for jid in moving_ids:
        master["jobs"][jid].update(host=a.target, gpu_index=assignments[jid], state="PENDING",
                                   attempt=0, migration_source=a.source)
    atomic_json(master_path, master)

    for host in (a.source, a.target):
        state_path = HERE / "runtime" / host / "live_state.json"
        if not state_path.exists():
            continue
        state = json.loads(state_path.read_text())
        state["training_total"] = counts[host]["train"]
        state["dependency_total"] = counts[host]["generate"] + counts[host]["validate"]
        if host == a.target:
            for row in moving:
                state["jobs"].setdefault(row["id"], {"kind": "train", "state": "PENDING", "attempt": 0,
                                                     "host": "gpu2", "gpu_index": assignments[row["id"]]})
                state["jobs"][row["id"]].update(state="PENDING", attempt=0, host="gpu2",
                                                 gpu_index=assignments[row["id"]])
            state["pending_training"] = len(moving)
        else:
            for jid in moving_ids:
                if jid in state.get("jobs", {}):
                    state["jobs"][jid].update(state="MIGRATED", migrated_to=a.target, migrated_at=report["created_at"])
            state["pending_training"] = sum(1 for r in hrows[host]
                                             if r["kind"] == "train" and state["jobs"].get(r["id"], {}).get("state") == "PENDING")
        state["mode"] = "ACTIVE_ADMISSION"
        state["status"] = None
        state["migration_updated_at"] = report["created_at"]
        atomic_json(state_path, state)

    with (HERE / "host_migrations.jsonl").open("a") as f:
        f.write(json.dumps(report, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
