#!/usr/bin/env python3
"""Validate and aggregate every numeric Task-IL field across the five seeds."""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def read_json(path):
    return json.loads(Path(path).read_text())


def read_jsonl(path):
    path = Path(path)
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.exists() else []


def write_csv(path, rows, columns=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = list(rows)
    if columns is None:
        columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def flatten(value, prefix="", excluded=()):
    """Return numeric leaves, retaining list/dict coordinates in field names."""
    out = {}
    if isinstance(value, dict):
        for key, item in value.items():
            key = str(key)
            if key in excluded:
                continue
            out.update(flatten(item, f"{prefix}.{key}" if prefix else key, excluded))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            if isinstance(item, (dict, list)):
                out.update(flatten(item, f"{prefix}[{index}]", excluded))
            elif numeric(item):
                out[f"{prefix}[{index}]"] = float(item)
    elif numeric(value):
        out[prefix] = float(value)
    return out


def class_rows(record, exp, seed, scope_keys):
    ids = record.get("class_ids")
    counts = record.get("class_counts")
    correct = record.get("class_correct")
    if not (isinstance(ids, list) and isinstance(counts, list) and isinstance(correct, list)):
        return []
    result = []
    for label, count, ncorrect in zip(ids, counts, correct):
        label, count, ncorrect = int(label), int(count), int(ncorrect)
        result.append({"experiment_id": exp, "seed": seed,
                       **{key: record.get(key) for key in scope_keys},
                       "class_id": label, "count": count, "correct": ncorrect,
                       "accuracy": ncorrect / count if count else None})
    return result


def add_measurements(measures, exp, seed, source, record, scope_keys, excluded=()):
    key = tuple((k, record.get(k)) for k in scope_keys)
    identity = (exp, source, key)
    skip = tuple(set(excluded) | set(scope_keys))
    for field, value in flatten(record, excluded=skip).items():
        measures[(identity, field)].append((seed, value))


def resolve_run_identity(output_dir, config, expected_jobs, expected):
    """Resolve a result folder via its ledger job ID when config omits experiment_id."""
    job = expected_jobs.get(Path(output_dir).name)
    if job is not None:
        exp = config.get("experiment_id") or job["config"]["experiment_id"]
        seed = int(config.get("seed", job["config"]["seed"]))
        pair = (exp, seed)
        if pair != (job["config"]["experiment_id"], int(job["config"]["seed"])):
            raise ValueError(f"result configuration disagrees with ledger identity: {output_dir}")
    else:
        exp = config.get("experiment_id")
        seed = int(config.get("seed", -1))
        pair = (exp, seed)
        job = expected.get(pair)
    if pair not in expected or job is None:
        raise ValueError(f"result is not in the requested ledger: {output_dir}")
    return pair, job


def validate_summary_round_count(summary, schedule, receipt):
    """Validate completed rounds against the schedule-bound verification receipt."""
    expected = receipt.get("rounds")
    if expected is None:
        value = schedule.get("rounds")
        if isinstance(value, int) and not isinstance(value, bool):
            expected = value
        elif isinstance(value, list):
            expected = len(value)
        elif isinstance(schedule.get("selected"), list):
            expected = len(schedule["selected"])
    if expected is None or summary.get("rounds") != expected:
        raise ValueError("final summary round count does not match the verified schedule")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", type=Path, default=HERE / "results")
    parser.add_argument("--output", type=Path, default=HERE / "aggregate")
    parser.add_argument("--allow-incomplete", action="store_true")
    args = parser.parse_args()

    ledger = [json.loads(line) for line in (HERE / "job_ledger.jsonl").read_text().splitlines() if line.strip()]
    expected = {(job["config"]["experiment_id"], int(job["config"]["seed"]))
                for job in ledger if job["kind"] == "train"}
    train_jobs = [job for job in ledger if job["kind"] == "train"]
    expected_jobs = {(job["config"]["experiment_id"], int(job["config"]["seed"])): job
                     for job in train_jobs}
    expected_by_id = {job["id"]: job for job in train_jobs}
    expected_by_exp = defaultdict(set)
    for exp, seed in expected:
        expected_by_exp[exp].add(seed)

    per_seed_summary = []
    measures = defaultdict(list)
    class_measurements = []
    found = set()
    run_dirs = sorted(args.results.glob("**/final_summary.json"))
    for summary_path in run_dirs:
        out = summary_path.parent
        config_path = out / "config.json"
        status_path = out / "status.json"
        if not config_path.exists() or not status_path.exists():
            continue
        cfg = read_json(config_path)
        status = read_json(status_path)
        pair, job = resolve_run_identity(out, cfg, expected_by_id, expected_jobs)
        exp, seed = pair
        if status.get("status") != "completed":
            continue
        receipt_path = out / "verification_receipt.json"
        if not receipt_path.exists():
            continue
        receipt = read_json(receipt_path)
        if (receipt.get("passed") is not True
                or receipt.get("job_id") != job["id"]
                or receipt.get("source_commit") != job["source_commit"]
                or receipt.get("experiment_id") != exp
                or int(receipt.get("seed", -1)) != seed):
            raise ValueError(f"verification receipt does not match the ledger for {pair}")
        schedule = read_json(out / "schedule.json")
        summary = read_json(summary_path)
        validate_summary_round_count(summary, schedule, receipt)
        for filename, expected_sha in receipt.get("artifact_sha256", {}).items():
            path = out / filename
            if filename.endswith((".pt", ".pth")):
                continue  # Model files stay on execution hosts.
            if not path.is_file():
                raise ValueError(f"verified artifact is missing locally: {path}")
            import hashlib
            actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
            if actual_sha != expected_sha:
                raise ValueError(f"artifact checksum mismatch: {path}")
        if pair in found:
            raise ValueError(f"duplicate terminal result for {pair}")
        found.add(pair)
        per_seed_summary.append({"experiment_id": exp, "seed": seed, **summary})
        add_measurements(measures, exp, seed, "final_summary", summary, (), excluded=())

        for filename, source, keys, excluded in (
            ("server_metrics.jsonl", "server_metrics", ("round", "task"),
             ("class_ids", "class_counts", "class_correct")),
            ("rounds.jsonl", "rounds", ("round",), ("outcomes", "active", "trained", "selected", "current_tasks", "historical_tasks")),
            ("client_metrics.jsonl", "client_metrics", ("round", "task", "client", "phase", "episode"), ()),
            ("communication_events.jsonl", "communication_events", ("round", "kind", "sender", "receiver"), ()),
        ):
            records = read_jsonl(out / filename)
            for record in records:
                add_measurements(measures, exp, seed, source, record, keys, excluded=excluded)
                if source == "server_metrics":
                    class_measurements.extend(class_rows(record, exp, seed, keys))
                if source == "rounds":
                    for outcome in record.get("outcomes", []):
                        expanded = {"round": record.get("round"), **outcome}
                        add_measurements(measures, exp, seed, "local_training", expanded,
                                         ("round", "client"), excluded=("client",))

    missing = sorted(expected - found)
    if missing and not args.allow_incomplete:
        raise SystemExit(f"refusing aggregation: {len(missing)} of {len(expected)} ledger runs lack verified results")
    for exp, seeds in expected_by_exp.items():
        present = {seed for found_exp, seed in found if found_exp == exp}
        if len(seeds) != 5 or len(present) != 5:
            if not args.allow_incomplete:
                raise SystemExit(f"{exp} has {len(present)}/5 verified seed results")

    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "final_summary_by_seed.csv", per_seed_summary)
    write_csv(args.output / "missing_runs.csv", ({"experiment_id": exp, "seed": seed} for exp, seed in missing))
    write_csv(args.output / "class_metrics_by_seed.csv", class_measurements)

    averages = []
    observations = []
    for ((exp, source, key), field), values in sorted(measures.items(), key=lambda item: repr(item[0])):
        nums = [value for _, value in values]
        row = {"experiment_id": exp, "source": source, "field": field,
               "n": len(nums), "mean": statistics.fmean(nums),
               "std_sample": statistics.stdev(nums) if len(nums) > 1 else None,
               "minimum": min(nums), "maximum": max(nums)}
        row.update(dict(key))
        averages.append(row)
        for seed, value in values:
            observations.append({"experiment_id": exp, "seed": seed, "source": source,
                                 **dict(key), "field": field, "value": value})
    write_csv(args.output / "metric_averages.csv", averages)
    write_csv(args.output / "observations_by_seed.csv", observations)

    class_stats = defaultdict(list)
    for row in class_measurements:
        for metric in ("count", "correct", "accuracy"):
            value = row.get(metric)
            if numeric(value):
                # Class IDs can recur across heads and rounds. Keep those
                # evaluation contexts separate when averaging across seeds.
                key = (row["experiment_id"], row.get("round"), row.get("task"),
                       row["class_id"], metric)
                class_stats[key].append((row["seed"], float(value)))
    class_avg = []
    for (exp, round_id, task_id, label, metric), pairs in sorted(class_stats.items(), key=lambda item: repr(item[0])):
        vals = [x[1] for x in pairs]
        class_avg.append({"experiment_id": exp, "round": round_id, "task": task_id,
                          "class_id": label, "metric": metric,
                          "n": len(vals), "mean": statistics.fmean(vals),
                          "std_sample": statistics.stdev(vals) if len(vals) > 1 else None})
    write_csv(args.output / "class_metrics_mean.csv", class_avg)

    inventory = {"expected_training_runs": len(expected), "verified_training_runs": len(found),
                 "missing_training_runs": len(missing), "seed_count_per_configuration": 5,
                 "configurations": len(expected_by_exp), "verified_by_experiment": {
                     exp: len({seed for found_exp, seed in found if found_exp == exp})
                     for exp in sorted(expected_by_exp)},
                 "complete": not missing, "means_include_only_verified_terminal_runs": True}
    (args.output / "aggregation_inventory.json").write_text(json.dumps(inventory, indent=2) + "\n")
    print(json.dumps(inventory, indent=2))


if __name__ == "__main__":
    main()
