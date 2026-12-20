"""Release held incremental experiments using completed validation pilots."""
from functools import lru_cache
import json
import math
from pathlib import Path

from campaign_participation import REVIEW_STAGES


def measures(summary):
    values = (summary.get("average_accuracy", summary.get("final_accuracy")),
              summary.get("average_forgetting", summary.get("forgetting")),
              summary.get("total_bytes"))
    if summary.get("evaluation_split") != "validation" or any(
        type(value) not in (int, float) or not math.isfinite(value) for value in values
    ) or values[2] <= 0:
        raise ValueError("pilot gate requires finite validation metrics and measured bytes")
    return dict(zip(("accuracy", "forgetting", "bytes"), values))


def qualifies(pilot, references):
    """Require a learning gain over each partial control and savings over full."""
    for reference in (references["random"], references["oldest"]):
        accuracy_gain = pilot["accuracy"] - reference["accuracy"]
        forgetting_gain = reference["forgetting"] - pilot["forgetting"]
        if min(accuracy_gain, forgetting_gain) < -1e-12 or max(accuracy_gain, forgetting_gain) <= 1e-12:
            return False
    return pilot["bytes"] < references["full"]["bytes"]


def screen(jobs, state, valid, artifact_digests):
    """Read each required result once and screen only supported held jobs."""
    by_id = {job["id"]: job for job in jobs}
    evidence = {}
    decisions = {}

    @lru_cache(maxsize=None)
    def verified(job_id):
        source = by_id[job_id]
        receipt = state.get(job_id, {})
        parent_artifacts = {key: state.get(key, {}).get("artifact_sha256", {})
                            for key in source["dependencies"]}
        if (receipt.get("status") != "completed" or not valid(source)
                or receipt.get("artifact_sha256") != artifact_digests(source)
                or receipt.get("dependency_artifacts") != parent_artifacts):
            return None
        output = next(path for path in source["artifacts"] if Path(path).name == "final_summary.json")
        try:
            return measures(json.loads(Path(output).read_text()))
        except (OSError, ValueError, TypeError, KeyError):
            return None

    def same_run_context(left, right):
        keys = ("setting_id", "training_seed", "clients", "stream_spec_sha256")
        return all(left["config"].get(key) == right["config"].get(key) for key in keys)

    for job in jobs:
        if job["stage"] not in REVIEW_STAGES:
            continue
        config = job["config"]
        gate = config["pilot_gate"]
        parents = gate["pilots"]
        controls = gate["controls"]
        if (gate["version"] != 1 or not parents or set(controls) != {"random", "oldest", "full"}
                or not set([*parents, *controls.values()]) <= set(job["dependencies"])):
            raise ValueError(f"invalid pilot gate for {job['semantic_id']}")
        for role, key in controls.items():
            control = by_id[key]
            expected_k = config["clients"] if role == "full" else config["k"]
            if (control["stage"] != "controls" or not same_run_context(job, control)
                    or control["config"]["policy"] != role or control["config"]["k"] != expected_k):
                raise ValueError(f"unmatched {role} control for {job['semantic_id']}")
        for key in parents:
            pilot = by_id[key]
            if (pilot["stage"] != "pilot" or not same_run_context(job, pilot)
                    or pilot["config"]["mechanism"] != config["mechanism"]
                    or pilot["config"]["k"] != config["k"]):
                raise ValueError(f"unmatched pilot for {job['semantic_id']}")
        if not config.get("runtime_compatible"):
            decisions[job["id"]] = "runtime_blocked"
            continue
        for key in parents:
            if key not in evidence:
                outcome = verified(key)
                references = {role: verified(ref) for role, ref in controls.items()}
                complete = outcome is not None and all(value is not None for value in references.values())
                evidence[key] = {"status": ("passed" if qualifies(outcome, references) else "failed")
                                 if complete else "missing_verified_evidence",
                                 "pilot": outcome, "controls": references}
        statuses = {evidence[key]["status"] for key in parents}
        decisions[job["id"]] = ("released" if "passed" in statuses else
                                "held_missing_evidence" if "missing_verified_evidence" in statuses else
                                "held_failed_gate")
    return decisions, evidence
