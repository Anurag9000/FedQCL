#!/usr/bin/env python3
"""Build one global priority ledger and launch its released stages."""

import argparse
from collections import Counter
from contextlib import ExitStack, contextmanager
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile

from build_incremental_campaign import LEDGER_NAMES
from campaign_participation import AUTOMATIC_STAGES, MECHANISMS, PARTIAL_K, validate_participation
from jsonl_io import open_jsonl, read_jsonl

ROOT = Path(__file__).resolve().parents[1]
LEDGERS = {"task_il": "signal_operator_tick_2938_m123.jsonl.gz", **LEDGER_NAMES}


GLOBAL_LEDGER = ROOT / "experiments" / "incremental_campaign_global_priority.jsonl"
RELEASED_LEDGER = GLOBAL_LEDGER.with_name("incremental_campaign_released.jsonl")
RELEASED_STAGES = AUTOMATIC_STAGES
STAGES = (*RELEASED_STAGES, "follow-up", "defer-operator", "defer-signal")
STAGE_RANK = {stage: rank for rank, stage in enumerate(STAGES, 1)}
SUITE_RANK = {suite: rank for rank, suite in enumerate(LEDGERS)}
CONTROL_RANK = {policy: rank for rank, policy in enumerate(("random", "oldest", "full"))}


def summarize(ledger, jobs):
    training = [job for job in jobs if job["kind"] == "train"]
    candidates, controls = validate_participation(jobs, 10, PARTIAL_K)

    def match_key(job):
        config = job["config"]
        return (config["setting_id"], config["training_seed"], config["clients"],
                config.get("data_root", config.get("dataset_root")))

    def control_key(job):
        config = job["config"]
        return match_key(job), config["policy"], config["k"]

    controls_by_key = Counter(map(control_key, controls))
    for job in candidates:
        match = match_key(job)
        for policy, k in (("random", job["config"]["k"]), ("full", match[2])):
            if controls_by_key[match, policy, k] != 1:
                raise ValueError(f"{ledger.name}: missing or duplicate {policy} control for {job['semantic_id']}")

    outputs = set()
    results = 0
    for job in training:
        paths = [Path(path) for path in job["artifacts"]]
        directory = next((path.parent for path in paths if path.name == "final_summary.json"), None)
        if (directory is None or directory.name != job["semantic_id"] or
                directory in outputs or any(not path.is_relative_to(directory) for path in paths)):
            raise ValueError(f"{ledger.name}: invalid or duplicate output path for {job['semantic_id']}")
        outputs.add(directory)
        results += all(path.is_file() for path in paths)

    return {
        "ledger": str(ledger.relative_to(ROOT)),
        "ledger_rows": len(jobs),
        "candidate_runs": len(candidates),
        "total_clients": 10,
        "candidate_k": sorted({job["config"]["k"] for job in candidates}),
        "controls": [{"job": job["semantic_id"], "policy": job["config"]["policy"],
                      "k": job["config"]["k"], "summary": job["artifacts"][0]} for job in controls],
        "runtime_blocked_candidates": sum(not job["config"].get("runtime_compatible") for job in candidates),
        "unique_training_output_paths": len(outputs),
        "training_artifact_sets_present": results,
    }, outputs


def priority_key(row):
    stage = row["stage"]
    suite = SUITE_RANK[row["suite"]]
    if stage == "data":
        return (STAGE_RANK[stage], row["kind"] != "generate", suite)
    if stage == "controls":
        return (STAGE_RANK[stage], CONTROL_RANK[row["policy"]], suite, row["k"])
    # Stage and signal/operator group outrank participation count. Within a
    # group, keep the k variants adjacent for each protocol and mechanism.
    return (STAGE_RANK[stage], int(row["signal_id"][1:]), row["operator"],
            MECHANISMS.index(row["mechanism"]), suite, row["k"])


def execution_status(job):
    stage = job["stage"]
    if job["kind"] in ("train", "analysis") and not job["config"].get("runtime_compatible"):
        return "runtime_blocked"
    if stage in RELEASED_STAGES:
        return "released"
    return "held_for_review"


def write_jsonl(path, rows):
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            for row in rows:
                handle.write(json.dumps(row, separators=(",", ":")) + "\n")
            handle.flush()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def build_priority_ledgers():
    reports = {}
    outputs = set()
    index = []
    released = {}
    for suite, name in LEDGERS.items():
        ledger = ROOT / "experiments" / name
        fingerprint = hashlib.sha256()
        jobs = read_jsonl(ledger)
        with open_jsonl(ledger, "rb") as handle:
            for line in handle:
                fingerprint.update(line)
        reports[suite], paths = summarize(ledger, jobs)
        reports[suite]["ledger_sha256"] = fingerprint.hexdigest()
        if outputs & paths:
            raise ValueError(f"duplicate output paths across campaigns in {suite}")
        outputs.update(paths)
        for source_line, job in enumerate(jobs, 1):
            config = job["config"]
            status = execution_status(job)
            row = {
                "id": job["id"], "job": job["semantic_id"], "suite": suite,
                "stage": job["stage"], "kind": job["kind"], "execution_status": status,
                "source_ledger": reports[suite]["ledger"], "source_line": source_line,
                "source_commit": job["source_commit"], "dependencies": job["dependencies"],
                "runtime_compatible": config.get("runtime_compatible"),
                "k": config.get("k"), "policy": config.get("policy"),
                "signal_id": config.get("legacy_signal_family_id"),
                "operator": config.get("comparison_operator"),
                "mechanism": config.get("mechanism"),
                "first_artifact": str(Path(job["artifacts"][0]).relative_to(ROOT)),
            }
            if config.get("runtime_block_reason"):
                row["runtime_block_reason"] = config["runtime_block_reason"]
            if job["stage"] in RELEASED_STAGES:
                if status != "released":
                    raise ValueError(f"released stage contains a blocked job: {row['job']}")
                released[job["id"]] = job
            index.append(row)

    index.sort(key=priority_key)
    seen = set()
    for order, row in enumerate(index, 1):
        key = row["id"]
        if key in seen or not set(row["dependencies"]) <= seen:
            raise ValueError(f"duplicate job ID or invalid global dependency order: {row['job']}")
        seen.add(key)
        row["global_order"] = order
        row["priority_tier"] = STAGE_RANK[row["stage"]]
        if key in released:
            if not set(row["dependencies"]) <= released.keys():
                raise ValueError(f"released job depends on a held job: {row['job']}")
            released[key] = {**released[key], "global_order": order}

    write_jsonl(GLOBAL_LEDGER, index)
    write_jsonl(RELEASED_LEDGER, (released[row["id"]] for row in index if row["id"] in released))
    totals = {key: sum(report[key] for report in reports.values()) for key in
              ("ledger_rows", "candidate_runs", "runtime_blocked_candidates",
               "unique_training_output_paths", "training_artifact_sets_present")}
    report = {
        "global_priority_ledger": str(GLOBAL_LEDGER),
        "released_execution_ledger": str(RELEASED_LEDGER),
        "suites": reports,
        "totals": totals,
        "stage_counts": dict(Counter(row["stage"] for row in index)),
        "execution_status_counts": dict(Counter(row["execution_status"] for row in index)),
        "released_stage_counts": dict(Counter(job["stage"] for job in released.values())),
    }
    return report


@contextmanager
def launcher_locks(execute):
    paths = [GLOBAL_LEDGER.with_suffix(".lock")]
    if execute:
        paths.extend((ROOT / "experiments" / name).with_suffix(".lock") for name in LEDGERS.values())
    with ExitStack() as stack:
        for path in sorted(paths):
            handle = stack.enter_context(path.open("a"))
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise SystemExit(f"another launcher owns {path}") from error
        yield


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="run globally ordered data, controls, pilots, diagnostics and offline replay")
    parser.add_argument("--source-commit", help="pin scientific source provenance when rebuilding ledgers")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--gpu-ids", default="0")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--retry-failed", action="store_true")
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")

    with launcher_locks(args.execute):
        if args.execute:
            from build_signal_operator_tick_campaign import build as build_task_il
            from build_incremental_campaign import build as build_incremental
            build_task_il(ROOT / "experiments" / LEDGERS["task_il"], args.source_commit)
            for suite in ("class_il", "domain_permuted", "domain_rotated"):
                build_incremental(suite, ROOT / "experiments" / LEDGERS[suite], args.source_commit)
        report = build_priority_ledgers()
        print(json.dumps(report, indent=2), flush=True)
        if args.execute:
            for suite, name in LEDGERS.items():
                runner = ("run_signal_operator_tick_campaign.py" if suite == "task_il"
                          else "run_incremental_campaign.py")
                command = [sys.executable, str(ROOT / "scripts" / runner),
                           "--ledger", str(ROOT / "experiments" / name)]
                if suite != "task_il":
                    command.extend(["--protocol", suite, "--stage", "pilot"])
                subprocess.run(command, cwd=ROOT, check=True)

            command = [sys.executable, str(ROOT / "scripts" / "run_campaign.py"),
                       "--ledger", str(RELEASED_LEDGER), "--resume", "--device", args.device,
                       "--gpu-ids", args.gpu_ids, "--workers", str(args.workers)]
            if args.retry_failed:
                command.append("--retry-failed")
            # Each stage finishes globally before submitting the next.
            for stage in RELEASED_STAGES:
                subprocess.run([*command, "--stage", stage], cwd=ROOT, check=True)
            review_sources = [item for name in LEDGERS.values()
                              for item in ("--review-source", str(ROOT / "experiments" / name))]
            subprocess.run([*command, "--pilot-review", "--review-order", str(GLOBAL_LEDGER),
                            *review_sources], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
