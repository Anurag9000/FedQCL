"""Participation counts and matched controls shared by the four tick suites."""

from collections import Counter
from pathlib import Path
import sys

from audit_task_only_tick_campaign import CONTROL, campaign_ticks, signal_groups

MECHANISMS = ("M1", "M2", "M3")
PARTIAL_K = (3, 5, 7)
ONLINE_STAGES = ("data", "controls", "pilot", "diagnostic")
AUTOMATIC_STAGES = (*ONLINE_STAGES, "offline-only")
REVIEW_STAGES = ("follow-up", "defer-operator", "defer-signal")
# Current update, gradient and curvature descriptors need evidence for both
# update geometry and current difficulty. Other learning probes use the
# matched prediction and difficulty pilots.
UPDATE_SIGNALS = {
    7, 10, 11, 15, 19, 23, 34, 38, 39, 40, 47, 48, 56, 67, 84, 85, 86,
    87, 88, 89, 99, 105, 125, 126, 127, 128, 147, 148, 149, 157, 162, 163,
    169, 170, 171, 172, 214, 215, 216, 218, 219, 221, 250,
}
RETENTION_GRADIENT_SIGNALS = {3, 62, 66, 165, 190}
TRANSFER_SIGNALS = {64, 113, 146, 158, 193, 196, 241, 244, 245, 247, 249}


def signal_evidence(signal, group):
    """Prespecify which two pilots justify exploring a new signal."""
    if group == "representativeness":
        return "activation_and_prototypes", (1, 5), "either"
    if group == "learning":
        if signal in UPDATE_SIGNALS:
            return "update_geometry_and_difficulty", (8, 14), "accuracy"
        return "predictions_and_difficulty", (2, 14), "accuracy"
    if group == "retention_transfer":
        if signal in RETENTION_GRADIENT_SIGNALS:
            return "replay_gradient_and_subspace", (8, 191), "forgetting"
        if signal in TRANSFER_SIGNALS:
            return "virtual_transfer_and_interference", (9, 243), "forgetting"
        return "held_out_retention_and_interference", (112, 243), "forgetting"
    raise ValueError(f"no evidence policy for new signal A{signal:02}")


def review_evidence(stage, signal, group):
    if stage == "defer-signal":
        return signal_evidence(signal, group)
    if signal in CONTROL:
        return "same_signal_diagnostic", (signal,), "complete"
    endpoint = {"learning": "accuracy", "retention_transfer": "forgetting"}.get(group, "either")
    return "same_signal_pilot", (signal,), endpoint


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


def wire_review(jobs):
    """Pair held jobs with pilots and controls from their own suite and k."""
    groups = signal_groups()
    predecessors = {}
    controls = {}
    for job in jobs:
        config = job["config"]
        if job["stage"] in {"pilot", "diagnostic"}:
            key = (int(config["legacy_signal_family_id"][1:]), config["mechanism"], config["k"])
            if key in predecessors:
                raise ValueError(f"multiple primary jobs for {key}")
            predecessors[key] = job["id"]
        elif job["stage"] == "controls":
            controls[config["policy"], config["k"]] = job["id"]
    for job in jobs:
        if job["stage"] not in REVIEW_STAGES:
            continue
        config = job["config"]
        signal = int(config["legacy_signal_family_id"][1:])
        mechanism, k = config["mechanism"], config["k"]
        basis, anchors, endpoint = review_evidence(job["stage"], signal, groups[signal])
        diagnostic = endpoint == "complete"
        sources = [predecessors[i, mechanism, k] for i in anchors]
        references = {policy: controls[policy, config["clients"] if policy == "full" else k]
                      for policy in ("random", "oldest", "full")}
        old_gate = config.get("pilot_gate", {})
        old_sources = set(old_gate.get("pilots", [])) | set(old_gate.get("diagnostics", []))
        old_sources.update(old_gate.get("controls", {}).values())
        config["pilot_gate"] = {"version": 2, "basis": basis, "endpoint": endpoint,
                                "pilots": [] if diagnostic else sources,
                                "diagnostics": sources if diagnostic else [], "controls": references}
        job["dependencies"] = [key for key in job["dependencies"] if key not in old_sources]
        job["dependencies"] = list(dict.fromkeys([*job["dependencies"], *sources, *references.values()]))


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
