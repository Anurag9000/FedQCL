"""Participation counts and matched controls shared by the four tick suites."""

from collections import Counter
from pathlib import Path
import sys

from audit_task_only_tick_campaign import campaign_ticks

MECHANISMS = ("M1", "M2", "M3")
PARTIAL_K = (3, 5, 7)
ONLINE_STAGES = ("data", "controls", "pilot", "diagnostic")
AUTOMATIC_STAGES = (*ONLINE_STAGES, "offline-only")


def wire_diagnostics(jobs):
    pilots = [job["id"] for job in jobs if job["stage"] == "pilot"]
    if not pilots:
        raise ValueError("diagnostics need a pilot cohort")
    for job in jobs:
        if job["stage"] == "diagnostic":
            job["dependencies"] = pilots.copy()


def wire_offline(jobs):
    diagnostics = [job["id"] for job in jobs if job["stage"] == "diagnostic"]
    controls = {job["config"]["k"]: job for job in jobs if job["stage"] == "controls"
                and job["config"]["policy"] == "random"}
    for job in jobs:
        if job["stage"] != "offline-only":
            continue
        config = job["config"]
        control = controls[config["k"]]
        source = next(path for path in control["artifacts"] if Path(path).name == "rounds.jsonl")
        output = str(Path(job["artifacts"][0]).parent / "offline_analysis.json")
        config.update(scope="incremental_offline_replay", offline_source=source)
        job.update(kind="analysis", dependencies=[control["id"], *diagnostics], artifacts=[output],
                   command=[sys.executable, "scripts/analyze_incremental_offline.py",
                            "--source", source, "--signal", config["legacy_signal_family_id"],
                            "--operator", config["comparison_operator"], "--policy", config["policy"],
                            "--k", str(config["k"]), "--output", output])


def control_plan(ks, clients):
    return [(policy, k) for k in ks for policy in ("random", "oldest")] + [("full", clients)]


def validate_participation(jobs, clients, ks):
    """Check that each signal/operator/mechanism has one run at every k."""
    training = [job for job in jobs if job["kind"] == "train" or job["stage"] == "offline-only"]
    controls = [job for job in training if job["stage"] == "controls"]
    candidates = [job for job in training if job["stage"] != "controls"]
    actual_controls = Counter((job["config"]["policy"], job["config"]["k"]) for job in controls)
    if any(job["config"]["clients"] != clients for job in training):
        raise ValueError("training ledger client counts disagree with the setting")
    if actual_controls != Counter(control_plan(ks, clients)):
        raise ValueError("ledger is missing a matched control or contains a duplicate control")

    keys = {(c["signal"], c["comparison_operator"], c["mechanism"], c["k"])
            for c in (job["config"] for job in candidates)}
    pairs = {(row["signal"], row["operator"]) for row in campaign_ticks()}
    if (any(job["stage"] == "out-of-scope" for job in candidates) or
            len(candidates) != len(keys) or
            keys != {(*pair, method, k) for pair in pairs for method in MECHANISMS for k in ks}):
        raise ValueError("ledger must cross every signal/operator pair with M1/M2/M3 and each k")
    if len({job["semantic_id"] for job in training}) != len(training):
        raise ValueError("training jobs must have unique semantic IDs")
    control_ids = {(job["config"]["policy"], job["config"]["k"]): job["id"] for job in controls}
    pilot_ids = {job["id"] for job in candidates if job["stage"] == "pilot"}
    diagnostic_ids = {job["id"] for job in candidates if job["stage"] == "diagnostic"}
    for job in candidates:
        if job["stage"] == "pilot":
            k = job["config"]["k"]
            expected = {control_ids[policy, k] for policy in ("random", "oldest")}
            expected.add(control_ids["full", clients])
            if not expected.issubset(job["dependencies"]):
                raise ValueError(f"pilot is missing matched control dependencies: {job['semantic_id']}")
        if job["stage"] == "diagnostic" and not pilot_ids.issubset(job["dependencies"]):
            raise ValueError(f"diagnostic is missing pilot dependencies: {job['semantic_id']}")
        if job["stage"] == "offline-only":
            expected = diagnostic_ids | {control_ids["random", job["config"]["k"]]}
            if job["kind"] != "analysis" or set(job["dependencies"]) != expected:
                raise ValueError(f"invalid offline analysis dependencies: {job['semantic_id']}")
    return candidates, controls
