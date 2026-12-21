#!/usr/bin/env python3
"""Export every held job's pilot and control links from the active ledgers."""
from __future__ import annotations

import csv
from pathlib import Path

from incremental_pilot_gate import MAX_LOSS, MIN_GAIN, screen
from jsonl_io import read_jsonl
from run_all_incremental_campaigns import LEDGERS

ROOT = Path(__file__).resolve().parents[1]
GLOBAL = ROOT / "experiments/incremental_campaign_global_priority.jsonl"
OUTPUT = ROOT / "experiments/incremental_campaign_pilot_gate_pairings.csv"


def main():
    jobs = {job["id"]: job for name in LEDGERS.values()
            for job in read_jsonl(ROOT / "experiments" / name)}
    index = read_jsonl(GLOBAL)
    if len(index) != len(jobs) or {item["id"] for item in index} != jobs.keys():
        raise ValueError("combined and source ledgers disagree")
    decisions, _ = screen(jobs.values(), {}, lambda _: False, lambda _: {})
    held = [item for item in index if item["execution_status"] == "held_for_review"]
    if {item["id"] for item in held} != decisions.keys():
        raise ValueError("combined and source ledgers disagree on held jobs")

    fields = (
        "held_job_id", "held_experiment_id", "suite", "stage", "signal_id",
        "operator", "mechanism", "k", "gate_basis", "pilot_job_ids",
        "pilot_experiment_ids", "diagnostic_job_id", "diagnostic_experiment_id",
        "random_control_job_id",
        "random_control_experiment_id", "oldest_control_job_id",
        "oldest_control_experiment_id", "full_control_job_id",
        "full_control_experiment_id", "other_dependency_job_ids", "endpoint",
        "min_gain_pp", "max_loss_pp", "release_conditions",
    )
    output = []
    index_by_id = {item["id"]: item for item in index}
    for item in held:
        job = jobs[item["id"]]
        config = job["config"]
        gate = config["pilot_gate"]
        if gate["version"] != 2 or item["dependencies"] != job["dependencies"]:
            raise ValueError("stale gate or dependency index: " + item["job"])
        pilots = [jobs[key] for key in gate["pilots"]]
        diagnostic = [jobs[key] for key in gate["diagnostics"]]
        controls = {role: jobs[key] for role, key in gate["controls"].items()}
        required = {source["id"] for source in [*pilots, *diagnostic, *controls.values()]}
        if any(index_by_id[key]["execution_status"] != "released" or
               index_by_id[key]["suite"] != item["suite"] for key in job["dependencies"]):
            raise ValueError("dependency outside the released suite: " + item["job"])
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
            "diagnostic_job_id": "".join(d["id"] for d in diagnostic),
            "diagnostic_experiment_id": "".join(d["semantic_id"] for d in diagnostic),
            "random_control_job_id": controls["random"]["id"],
            "random_control_experiment_id": controls["random"]["semantic_id"],
            "oldest_control_job_id": controls["oldest"]["id"],
            "oldest_control_experiment_id": controls["oldest"]["semantic_id"],
            "full_control_job_id": controls["full"]["id"],
            "full_control_experiment_id": controls["full"]["semantic_id"],
            "other_dependency_job_ids": ";".join(key for key in job["dependencies"] if key not in required),
            "endpoint": gate["endpoint"],
            "min_gain_pp": MIN_GAIN * 100 if pilots else "",
            "max_loss_pp": MAX_LOSS * 100 if pilots else "",
            "release_conditions": ("All listed pilots must pass against both partial controls and use fewer bytes than full."
                                   if pilots else "Same-signal diagnostic and all controls must have verified validation results."),
        })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    print(f"wrote {len(output)} verified gate mappings to {OUTPUT}")


if __name__ == "__main__":
    main()
