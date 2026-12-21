#!/usr/bin/env python3
"""Materialize the 2,938-tick x M1/M2/M3 task-only screening campaign.

This only builds a ledger. The runtime compatibility gate deliberately keeps
audited-but-unimplemented signal/operator pairs visible and blocks execution
until their report adapters are implemented.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from campaign_participation import control_plan, wire_diagnostics, wire_offline, wire_review
from audit_task_only_tick_campaign import (
    TICK_AUDIT as AUDIT, campaign_ticks, classify, signal_groups, DISPOSITION_ORDER, STAGES,
)
from jsonl_io import read_jsonl, write_jsonl_atomic
from campaign_ledger_identity import preserve_logical_ids

ROOT = Path(__file__).resolve().parents[1]
SETTING = ROOT / "configs/sync/settings/TASK_ONLY.json"
METHODS = {
    "M1": ("own", ["--sync-local-reference", "last_sync"]),
    "M2": ("server", ["--sync-bank-reference", "aggregate"]),
    "M3": ("peer", ["--sync-peer-transport", "central"]),
}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def build(output, source_commit_override=None):
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "system"))
    from core_suite import read_core_signal_entries, CORE_RUNTIME_FLAGS
    from selector_naming import canonical_selector_name, selector_dimensions
    from flcore.sync.comparison_registry import native_operators
    from flcore.sync.backbone import BACKBONE
    from flcore.sync.bandwidth import ARTIFACTS as COMM_ARTIFACTS

    source_commit = source_commit_override or subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("source commit must be a full lowercase Git SHA-1")
    by_signal = {}
    for entry in read_core_signal_entries(include_research=True):
        sid = entry["id"].split("-")[0]
        by_signal.setdefault(sid, entry)
    setting = json.loads(SETTING.read_text())
    setting_hash = hashlib.sha256(SETTING.read_bytes()).hexdigest()
    setting_id = setting["setting_id"]
    clients = setting["clients"]
    selection_ks = setting["selection_ks"]
    tasks = setting["tasks"]
    rounds = tasks * setting["windows"]
    classes = setting["classes_per_task"]
    public_per_class = setting["public_probe_per_class"]
    validation_per_class = setting["validation_per_class"]
    data_root = ROOT / "research_data" / f"{setting_id}-seed42-tick2938-{setting_hash[:12]}"
    stream_config = {"campaign": "signal_operator_tick_2938", "setting_id": setting_id,
                     "setting_name": setting["setting_name"], "regime": setting["setting"],
                     "partition_seed": 42, "clients": clients, "dataset": "cifar100",
                     "controlled_stream": True, "stream_spec_sha256": setting_hash,
                     "data_root": str(data_root)}
    jobs = []

    def add(stage, kind, semantic_id, config, command, dependencies, artifacts):
        identity = {k: v for k, v in config.items() if k != "data_root"}
        jid = digest([kind, semantic_id, source_commit, identity])[:16]
        jobs.append({"id": jid, "semantic_id": semantic_id, "stage": stage, "kind": kind,
                     "config": config, "command": command, "dependencies": dependencies,
                     "artifacts": [str(x) for x in artifacts], "source_commit": source_commit,
                     "schema": 2})
        return jid

    generate = add("data", "generate", f"{setting_id}-seed42-generate-tick2938", stream_config,
                   [sys.executable, "scripts/generate_streams.py",
                    "--dataset", "cifar100", "--seed", "42", "--clients", str(clients),
                    "--output", str(data_root), "--public-probe-per-class", str(public_per_class),
                    "--validation-per-class", str(validation_per_class),
                    "--controlled-stream", str(SETTING), "--download"], [], [data_root / "manifest.json"])
    validation = add("data", "validate", f"{setting_id}-seed42-validate-tick2938", stream_config,
                     [sys.executable, "scripts/validate_streams.py", str(data_root), "--receipt",
                      str(data_root / "validation_receipt.json"), "--verify-source"], [generate],
                     [data_root / "validation_receipt.json",
                      *[data_root / "ground_truth" / n for n in
                        ("distributions.npz", "specification.json", "allocation_index.npz")]])

    ticks = campaign_ticks()
    audit_sha256 = hashlib.sha256(AUDIT.read_bytes()).hexdigest()
    output_root = ROOT / "research_results" / f"signal-operator-tick-2938-task-only-{source_commit[:12]}-{setting_hash[:12]}"
    groups = signal_groups()
    for tick in ticks:
        entry = by_signal.get(tick["signal_id"])
        if entry is None or entry["signal"] != tick["signal"]:
            raise ValueError(f"signal mapping mismatch: {tick['signal_id']} {tick['signal']}")
        sid_num = int(tick["signal_id"][1:])
        runtime_ok = tick["operator"] in native_operators(sid_num)
        for method, (policy, method_flags) in METHODS.items():
            disposition, _, _ = classify(sid_num, tick["operator"], groups[sid_num])
            selector = f"{tick['signal_id']}-{method}~{tick['operator']}"
            signal_flags = [x for x in entry["flags"] if x not in
                            ("--sync-local-reference", "last_sync", "--sync-bank-reference", "aggregate",
                             "--sync-peer-transport", "central")]
            flags = [*signal_flags, "--sync-comparison", tick["operator"],
                     "--sync-comparison-view", "native", *method_flags, *CORE_RUNTIME_FLAGS]
            dims = selector_dimensions(selector, tick["signal"], method, policy, flags)
            canonical = canonical_selector_name(selector, tick["signal"], method, policy, flags)
            for selection_k in selection_ks:
                semantic = (f"{setting_id}-seed42-k{selection_k}-signal-{tick['signal_id']}-operator-"
                            f"{tick['operator']}-{method}")
                out = output_root / semantic
                config = {**stream_config, "experiment_id": semantic, "legacy_experiment_id": selector,
                          "canonical_selector_name": canonical, **dims, "selector_id": canonical,
                          "legacy_selector_id": selector, "signal": tick["signal"], "mechanism": method,
                          "policy": policy, "k": selection_k, "selection_mode": "fixed", "threshold": 0.1,
                          "max_skip": 4, "backbone": BACKBONE, "memory": 500,
                          "replay_batch": 13, "training_seed": 42, "learning_rate": 0.005,
                          "evaluation_split": "validation", "tasks": tasks, "rounds": rounds,
                          "flags": flags, "selection_timing": "pretrain",
                          "public_probe_per_class": public_per_class,
                          "validation_per_class": validation_per_class,
                          "counterfactual_rounds": setting["counterfactual_rounds"],
                          "audit_source_sha256": audit_sha256,
                          "comparison_tick_id": f"{tick['signal_id']}~{tick['operator']}",
                          "audit_verdict": tick["verdict"], "audit_reason_code": tick["reason_code"],
                          "scientific_disposition": disposition,
                          "runtime_compatible": runtime_ok,
                          "runtime_block_reason": None if runtime_ok else "no native comparison registry/dispatch entry"}
                command = [sys.executable, "main.py", "-data", str(data_root), "-m", "resnet18",
                           "-algo", "FedAvg", "-tasks", str(tasks), "-nb", str(classes), "-nc", str(clients),
                           "-gr", str(rounds - 1), "-lbs", "13", "-lr", "0.005", "-ls", "5",
                           "-memory_size", str(config["memory"]), "-memory_batch_size", "13", "-seed", "42",
                           "--sync-er", "--sync-memory-profile", "uniform", "--sync-aggregation", "complete",
                           "--sync-weighting", "current", "--sync-local-capture", "--sync-policy", policy,
                           "--sync-k", str(selection_k), "--sync-mode", "fixed", "--sync-threshold", "0.1",
                           "--sync-max-skip", "4", "--sync-output", str(out), "--sync-checkpoint",
                           "--sync-eval-split", "validation", *flags]
                add(STAGES[disposition], "train", semantic, config, command, [validation],
                    [out / name for name in ("final_summary.json", "status.json", "communication_events.jsonl",
                                             "server_metrics.jsonl", "server.pt", "provenance.json", "rounds.jsonl",
                                             "config.json", "decisions.jsonl", "report_arrivals.jsonl",
                                             "counterfactuals.jsonl", *COMM_ARTIFACTS,
                                             "heldout_test_metrics.json", "matched_byte_plan.json",
                                             "matched_byte_count_schedule.json",
                                             "analysis/ground_truth_comparison.json",
                                             *[f"ground_truth/{name}" for name in
                                               ("dataset_manifest.json", "validation_receipt.json",
                                                "distributions.npz", "specification.json", "allocation_index.npz")])])

    all_train = jobs[2:]
    jobs = jobs[:2]
    template = all_train[0]
    baseline_ids = {}
    for policy, k in control_plan(selection_ks, clients):
        selector = f"B-{policy.upper()}"
        dimensions = selector_dimensions(selector, "none", "baseline", policy, [])
        semantic = f"{setting_id}-seed42-k{k}-{selector}"
        out = output_root / semantic
        config = {**template["config"], **dimensions, "experiment_id": semantic,
                  "legacy_experiment_id": semantic, "canonical_selector_name": dimensions["selection_policy"],
                  "selector_id": selector, "signal": "none", "mechanism": "baseline",
                  "policy": policy, "k": k, "flags": list(CORE_RUNTIME_FLAGS), "runtime_compatible": True,
                  "scientific_disposition": "CONTROL"}
        for field in ("comparison_tick_id", "audit_verdict", "audit_reason_code", "runtime_block_reason"):
            config.pop(field)
        command = template["command"][:template["command"].index("--sync-signal")] + list(CORE_RUNTIME_FLAGS)
        if policy=="random":
            command.append("--sync-offline-probes")
            config["flags"].append("--sync-offline-probes")
        for flag, value in (("--sync-policy", policy), ("--sync-k", str(k)), ("--sync-output", str(out))):
            command[command.index(flag)+1] = value
        source_out = Path(template["artifacts"][0]).parent
        artifacts = [out / Path(p).relative_to(source_out) for p in template["artifacts"]
                     if Path(p).name not in {"matched_byte_plan.json", "matched_byte_count_schedule.json"}]
        baseline_ids[policy, k] = add("controls", "train", semantic, config, command, [validation], artifacts)
    stage_order = {STAGES[name]: index for index, name in enumerate(DISPOSITION_ORDER)}
    for job in sorted(all_train, key=lambda row: stage_order[row["stage"]]):
        if job["stage"] == "pilot":
            k = job["config"]["k"]
            job["dependencies"] = [baseline_ids["random", k], baseline_ids["oldest", k], baseline_ids["full", clients]]
        jobs.append(job)
    wire_diagnostics(jobs)
    wire_offline(jobs)
    wire_review(jobs)
    for order, job in enumerate(jobs, 1):
        job["suite_order"] = order
    output.parent.mkdir(parents=True, exist_ok=True)
    previous = read_jsonl(output) if output.is_file() else []
    jobs = preserve_logical_ids(jobs, previous)
    write_jsonl_atomic(output, jobs)
    blocked = [j for j in all_train if not j["config"]["runtime_compatible"]]
    summary = {"ledger": str(output), "source_commit": source_commit, "audit_tick_pairs": len(ticks),
               "setting_id": setting_id, "stream_spec_sha256": setting_hash, "data_root": str(data_root),
               "audit_source_sha256": audit_sha256,
               "mechanisms": ["M1", "M2", "M3"], "selection_ks": selection_ks,
               "planned_training_jobs": sum(j["kind"] == "train" for j in all_train),
               "offline_analysis_jobs": sum(j["kind"] == "analysis" for j in all_train),
               "runtime_enabled_jobs": len(all_train) - len(blocked), "runtime_blocked_jobs": len(blocked),
               "training_controls": len(baseline_ids), "stage_counts": dict(Counter(j["stage"] for j in jobs)),
               "shared_data_jobs": 2, "total_ledger_jobs": len(jobs),
               "blocked_tick_pairs": len({j["config"]["comparison_tick_id"] for j in blocked}),
               "result_root": str(output_root)}
    ledger_stem = output.name.removesuffix(".jsonl.gz").removesuffix(".jsonl")
    summary_path = output.with_name(ledger_stem + ".summary.json")
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return jobs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=ROOT / "experiments" / "signal_operator_tick_2938_m123.jsonl.gz")
    p.add_argument("--source-commit", help="pin scientific source provenance independently of this builder checkout")
    a = p.parse_args()
    build(a.output.resolve(), a.source_commit)


if __name__ == "__main__":
    main()
