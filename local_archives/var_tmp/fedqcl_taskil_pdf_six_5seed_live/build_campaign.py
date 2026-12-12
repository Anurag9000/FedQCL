#!/usr/bin/env python3
"""Build the six PDF Task-IL studies at five recorded random seeds."""
from __future__ import annotations

import importlib.util
import json
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
LEDGER = HERE / "job_ledger.jsonl"
SEED_MANIFEST = HERE / "seed_manifest.json"
CAMPAIGN = "task_il_pdf_six_5seed"
EXECUTION_COMMIT = "856e82d24ee838485af4e2819113b30468d6ccb2"
FAMILIES = {1, 2, 3, 5, 7, 10}


def load_builder():
    sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location(
        "task_il_ledger_builder", ROOT / "scripts" / "build_task_il_ledger.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def seeds():
    if SEED_MANIFEST.exists():
        return json.loads(SEED_MANIFEST.read_text())["seeds"]
    chosen = sorted(secrets.SystemRandom().sample(range(10_000, 100_000), 5))
    record = {
        "campaign": CAMPAIGN,
        "selection_method": "five unique values sampled uniformly without replacement from 10000..99999 using Python SystemRandom",
        "seeds": chosen,
    }
    SEED_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    SEED_MANIFEST.write_text(json.dumps(record, indent=2) + "\n")
    return chosen


def rewrite_path(value: str) -> str:
    value = value.replace(
        str(ROOT / "research_data" / "task_il_48"),
        str(ROOT / "research_data" / CAMPAIGN),
    )
    value = value.replace(
        str(ROOT / "research_results" / "task_il_48"),
        str(ROOT / "research_results" / CAMPAIGN),
    )
    return value


def main():
    if LEDGER.exists():
        raise FileExistsError(f"refusing to overwrite existing campaign ledger: {LEDGER}")
    builder = load_builder()
    all_entries = builder.read_entries()
    chosen_entries = [row for row in all_entries if row["family"] in FAMILIES]
    if len(chosen_entries) != 34:
        raise ValueError(f"expected 34 ledger entries in six selected families, got {len(chosen_entries)}")
    builder.read_entries = lambda: chosen_entries
    jobs = builder.build(LEDGER, seeds=seeds(), split="test", suite="extended")

    # The remote execution checkouts are at 856e82d. The subsequent local
    # commits only add archival documentation; the Task-IL source files used
    # by this campaign are byte-for-byte identical at both revisions.
    for job in jobs:
        job["source_commit"] = EXECUTION_COMMIT
        job["campaign_id"] = CAMPAIGN
        job["command"] = [rewrite_path(x) if isinstance(x, str) else x for x in job["command"]]
        job["artifacts"] = [rewrite_path(x) for x in job["artifacts"]]
        if job["kind"] == "train":
            job["config"]["data_root"] = rewrite_path(job["config"]["data_root"])

    tmp = LEDGER.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(job, sort_keys=True) + "\n" for job in jobs))
    tmp.replace(LEDGER)
    train = [job for job in jobs if job["kind"] == "train"]
    counts = {}
    for job in train:
        counts[job["config"]["experiment_id"]] = counts.get(job["config"]["experiment_id"], 0) + 1
    print(json.dumps({
        "campaign": CAMPAIGN,
        "seeds": seeds(),
        "families": sorted(FAMILIES),
        "unique_config_entries": len(chosen_entries),
        "training_jobs": len(train),
        "dependency_jobs": len(jobs) - len(train),
        "total_jobs": len(jobs),
        "counts_by_experiment": counts,
        "ledger": str(LEDGER),
    }, indent=2))


if __name__ == "__main__":
    main()
