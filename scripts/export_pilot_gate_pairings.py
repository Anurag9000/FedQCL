#!/usr/bin/env python3
"""Export every held job's pilot and control links from the active ledgers."""
from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = ROOT / "experiments/incremental_campaign_global_priority.jsonl"
SUITES = (
    ROOT / "experiments/signal_operator_tick_2938_m123.jsonl.gz",
    ROOT / "experiments/class_incremental_signal_operator_2938_m123.jsonl.gz",
    ROOT / "experiments/domain_permuted_cifar100_signal_operator_2938_m123.jsonl.gz",
    ROOT / "experiments/domain_rotated_cifar100_signal_operator_2938_m123.jsonl.gz",
)
OUTPUT = ROOT / "experiments/incremental_campaign_pilot_gate_pairings.csv"


def rows(path: Path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        yield from map(json.loads, stream)


def main():
    jobs = {job["id"]: job for path in SUITES for job in rows(path)}
    index = list(rows(GLOBAL))
    if len(index) != 84996 or len(jobs) != 84996:
        raise ValueError("active ledgers do not contain the expected 84,996 jobs")

    fields = (
        "held_job_id", "held_experiment_id", "suite", "stage", "signal_id",
        "operator", "mechanism", "k", "gate_basis", "pilot_job_ids",
        "pilot_experiment_ids", "random_control_job_id",
        "random_control_experiment_id", "oldest_control_job_id",
        "oldest_control_experiment_id", "full_control_job_id",
        "full_control_experiment_id", "release_conditions",
    )
    output = []
    held = [item for item in index if item["execution_status"] == "held_for_review"]
    for item in held:
        job = jobs[item["id"]]
        config = job["config"]
        gate = config["pilot_gate"]
        pilots = [jobs[key] for key in gate["pilots"]]
        controls = {role: jobs[key] for role, key in gate["controls"].items()}
        required = set(gate["pilots"]) | {value["id"] for value in controls.values()}
        if not required <= set(job["dependencies"]):
            raise ValueError("gate references missing from dependencies: " + item["job"])
        if not pilots or set(controls) != {"random", "oldest", "full"}:
            raise ValueError("incomplete gate mapping: " + item["job"])
        if any(p["config"]["mechanism"] != config["mechanism"] or
               p["config"]["k"] != config["k"] for p in pilots):
            raise ValueError("pilot mechanism or k mismatch: " + item["job"])
        if any(c["config"]["policy"] != role or
               c["config"]["k"] != (10 if role == "full" else config["k"])
               for role, c in controls.items()):
            raise ValueError("control policy or k mismatch: " + item["job"])
        output.append({
            "held_job_id": item["id"],
            "held_experiment_id": item["job"],
            "suite": item["suite"],
            "stage": item["stage"],
            "signal_id": item["signal_id"],
            "operator": item["operator"],
            "mechanism": item["mechanism"],
            "k": item["k"],
            "gate_basis": gate["basis"],
            "pilot_job_ids": ";".join(p["id"] for p in pilots),
            "pilot_experiment_ids": ";".join(p["semantic_id"] for p in pilots),
            "random_control_job_id": controls["random"]["id"],
            "random_control_experiment_id": controls["random"]["semantic_id"],
            "oldest_control_job_id": controls["oldest"]["id"],
            "oldest_control_experiment_id": controls["oldest"]["semantic_id"],
            "full_control_job_id": controls["full"]["id"],
            "full_control_experiment_id": controls["full"]["semantic_id"],
            "release_conditions": (
                "Each referenced pilot and random/oldest/full control must have a "
                "completed, valid result with matching artifact digests, dependency "
                "digests and validation metrics. A pilot passes if its validation "
                "accuracy is no lower and forgetting no higher than both matched "
                "random and oldest-first controls, with at least one strict gain "
                "against each; its measured bytes must be lower than full "
                "participation. Release if at least one linked pilot passes."
            ),
        })

    if len(output) != 84168:
        raise ValueError("expected 84,168 held jobs, found " + str(len(output)))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    print(f"wrote {len(output)} verified gate mappings to {OUTPUT}")


if __name__ == "__main__":
    main()
