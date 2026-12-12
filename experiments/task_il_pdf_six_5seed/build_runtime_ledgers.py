#!/usr/bin/env python3
"""Assign the six-study, five-seed ledger to the authorized GPU hosts."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
LEDGER = HERE / "job_ledger.jsonl"
HOSTS = {
    "mtech": {
        "repo": "/home/anurag24092/Projects/FedQCL_Task",
        "python": "/home/anurag24092/.venvs/fedqcl-sync-py312/bin/python",
        "gpus": ["0"],
    },
    "v100": {
        "repo": "/home/anurag24092/Projects/FedQCL_Task",
        "python": "/home/anurag24092/.venvs/fedqcl-taskil-py312/bin/python",
        "gpus": ["0"],
    },
    "iiitd": {
        "repo": "/home/anurag/Projects/FedQCL_Task",
        "python": "/home/anurag/.venvs/fedqcl-taskil-py312/bin/python",
        "gpus": ["0"],
    },
    "h100": {
        "repo": "/home/rl-group4/Projects/FedQCL_Task",
        "python": "/home/rl-group4/.venvs/fedqcl-sync-py312/bin/python",
        "gpus": ["0", "1"],
    },
}


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows))
    tmp.replace(path)


def owner(config):
    family = config["family"]
    if family == 1:
        return "iiitd" if config["curriculum"] == "joint" else "h100"
    if family == 2 or family == 7:
        return "h100"
    if family == 3:
        return "v100" if config["clients"] == 10 else "mtech"
    if family == 5:
        return "v100" if config["width"] == 4 else "h100"
    if family == 10:
        return "h100" if config["width"] == 5 else "mtech"
    raise ValueError(f"unmapped PDF experiment family: {family}")


def remap(value, source_root, destination_root, python):
    if isinstance(value, str):
        value = value.replace(str(source_root), destination_root)
        return python if value == "__CAMPAIGN_PYTHON__" else value
    if isinstance(value, list):
        return [remap(item, source_root, destination_root, python) for item in value]
    if isinstance(value, dict):
        return {key: remap(item, source_root, destination_root, python) for key, item in value.items()}
    return value


def main():
    rows = read_rows(LEDGER)
    if sum(row["kind"] == "train" for row in rows) != 170:
        raise ValueError("expected 170 training entries")
    train_jobs = [row for row in rows if row["kind"] == "train"]
    assigned = defaultdict(list)
    for job in train_jobs:
        job["execution_host"] = owner(job["config"])
        assigned[job["execution_host"]].append(job)

    # Balance H100 work across both devices by estimated local-training work.
    device_jobs = {}
    for host, jobs in assigned.items():
        devices = HOSTS[host]["gpus"]
        buckets = {gpu: [] for gpu in devices}
        loads = {gpu: 0 for gpu in devices}
        for job in sorted(jobs, key=lambda j: (-j["config"].get("local_training_rounds", 1), j["id"])):
            gpu = min(devices, key=lambda x: (loads[x], x))
            buckets[gpu].append(job)
            loads[gpu] += job["config"].get("local_training_rounds", 1) * job["config"].get("clients", 1)
            job["gpu_index"] = gpu
        device_jobs[host] = buckets

    # Every dataset plan stays on one host; that host owns all of its runs.
    host_train_ids = {host: {job["id"] for job in jobs} for host, jobs in assigned.items()}
    host_rows = {}
    source_root = ROOT
    for host, jobs in assigned.items():
        wanted = {job["id"] for job in jobs}
        stack = list(wanted)
        by_id = {row["id"]: row for row in rows}
        while stack:
            for dep in by_id[stack.pop()]["dependencies"]:
                if dep not in wanted:
                    wanted.add(dep)
                    stack.append(dep)
        selected = [row for row in rows if row["id"] in wanted]
        for row in selected:
            row["execution_host"] = host
            row["command"] = ["__CAMPAIGN_PYTHON__" if i == 0 else x for i, x in enumerate(row["command"])]
        host_root = HOSTS[host]["repo"]
        python = HOSTS[host]["python"]
        selected = [remap(row, source_root, host_root, python) for row in selected]
        host_rows[host] = selected
        write_jsonl(HERE / "runtime" / host / "job_ledger.jsonl", selected)

        for gpu, gpu_train in device_jobs[host].items():
            train_ids = {job["id"] for job in gpu_train}
            keep = set(train_ids)
            todo = list(train_ids)
            while todo:
                for dep in by_id[todo.pop()]["dependencies"]:
                    if dep not in keep:
                        keep.add(dep)
                        todo.append(dep)
            gpu_selected = [row for row in rows if row["id"] in keep]
            for row in gpu_selected:
                row["execution_host"] = host
                if row["kind"] == "train":
                    row["gpu_index"] = gpu
                row["command"] = ["__CAMPAIGN_PYTHON__" if i == 0 else x for i, x in enumerate(row["command"])]
            gpu_selected = [remap(row, source_root, host_root, python) for row in gpu_selected]
            write_jsonl(HERE / "runtime" / host / f"gpu{gpu}" / "job_ledger.jsonl", gpu_selected)

    write_jsonl(LEDGER, rows)
    state = {
        "campaign": "task_il_pdf_six_5seed",
        "source_commit": rows[0]["source_commit"],
        "ledger": str(LEDGER),
        "training_total": 170,
        "dependency_total": 90,
        "jobs": {
            row["id"]: {
                "kind": row["kind"],
                "state": "PENDING",
                "host": row.get("execution_host"),
                "gpu_index": row.get("gpu_index"),
                "attempt": 0,
            }
            for row in rows
        },
    }
    (HERE / "campaign_state.json").write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    print(json.dumps({
        "training_jobs_by_host": {host: len(jobs) for host, jobs in assigned.items()},
        "training_jobs_by_device": {host: {gpu: len(items) for gpu, items in buckets.items()}
                                    for host, buckets in device_jobs.items()},
        "dependency_jobs_by_host": {host: sum(row["kind"] != "train" for row in data)
                                     for host, data in host_rows.items()},
        "campaign_state": str(HERE / "campaign_state.json"),
    }, indent=2))


if __name__ == "__main__":
    main()
