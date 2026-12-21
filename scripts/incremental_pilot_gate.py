"""Release held incremental experiments using completed validation pilots."""
from functools import lru_cache
import json
import math
from pathlib import Path

from campaign_participation import REVIEW_STAGES, review_evidence, signal_groups

MIN_GAIN = 0.005
MAX_LOSS = 0.0025
EPSILON = 1e-12
ENDPOINTS = {"accuracy", "forgetting", "either"}


def measures(summary):
    values = (summary.get("average_accuracy", summary.get("final_accuracy")),
              summary.get("average_forgetting", summary.get("forgetting")),
              summary.get("total_bytes"))
    if summary.get("evaluation_split") != "validation" or any(
        type(value) not in (int, float) or not math.isfinite(value) for value in values
    ) or values[2] <= 0:
        raise ValueError("pilot gate requires finite validation metrics and measured bytes")
    return dict(zip(("accuracy", "forgetting", "bytes"), values))


def qualifies(pilot, references, endpoint=None):
    """Require a learning gain over each partial control and savings over full."""
    gains = []
    for reference in (references["random"], references["oldest"]):
        accuracy_gain = pilot["accuracy"] - reference["accuracy"]
        forgetting_gain = reference["forgetting"] - pilot["forgetting"]
        if endpoint is None:
            if min(accuracy_gain, forgetting_gain) < -EPSILON or max(accuracy_gain, forgetting_gain) <= EPSILON:
                return False
            continue
        if min(accuracy_gain, forgetting_gain) < -MAX_LOSS - EPSILON:
            return False
        gains.append((accuracy_gain, forgetting_gain))
    if endpoint is not None:
        endpoints = {"accuracy": (0,), "forgetting": (1,), "either": (0, 1)}[endpoint]
        if not any(all(gain[index] >= MIN_GAIN - EPSILON for gain in gains) for index in endpoints):
            return False
    return pilot["bytes"] < references["full"]["bytes"]


def observed_comparison(job, *, allow_zero):
    """Require a recorded comparison after the all-client bootstrap."""
    path = next(path for path in job["artifacts"] if Path(path).name == "decisions.jsonl")
    with Path(path).open(encoding="utf-8") as stream:
        for line in stream:
            decision = json.loads(line)
            if decision["round"] == 0:
                continue
            if job["config"]["mechanism"] == "M3":
                values = (row["distance"] for row in decision["coverage"].values())
            else:
                values = decision["scores"].values()
            if any(type(value) in (int, float) and math.isfinite(value)
                   and (allow_zero or value > EPSILON) for value in values):
                return True
    return False


def screen(jobs, state, valid, artifact_digests):
    """Read each required result once and screen only supported held jobs."""
    by_id = {job["id"]: job for job in jobs}
    evidence = {}
    decisions = {}
    groups = signal_groups()

    @lru_cache(maxsize=None)
    def verified_artifacts(job_id):
        source = by_id[job_id]
        receipt = state.get(job_id, {})
        parent_artifacts = {key: state.get(key, {}).get("artifact_sha256", {})
                            for key in source["dependencies"]}
        return (receipt.get("status") == "completed"
                and receipt.get("dependency_artifacts") == parent_artifacts
                and all(verified_artifacts(key) for key in source["dependencies"])
                and valid(source) and receipt.get("artifact_sha256") == artifact_digests(source))

    @lru_cache(maxsize=None)
    def verified(job_id):
        if not verified_artifacts(job_id):
            return None
        output = next(path for path in by_id[job_id]["artifacts"] if Path(path).name == "final_summary.json")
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
        diagnostics = gate.get("diagnostics", [])
        controls = gate["controls"]
        legacy = gate["version"] == 1
        endpoint = None if legacy else gate.get("endpoint")
        sources = [*parents, *diagnostics]
        valid_sources = (bool(parents) and not diagnostics if legacy else
                         (len(diagnostics) == 1 and not parents if endpoint == "complete" else
                          endpoint in ENDPOINTS and len(parents) == (2 if job["stage"] == "defer-signal" else 1)
                          and not diagnostics))
        if (gate["version"] not in {1, 2} or not valid_sources or len(set(sources)) != len(sources)
                or set(controls) != {"random", "oldest", "full"}
                or not set([*sources, *controls.values()]) <= set(job["dependencies"])):
            raise ValueError(f"invalid pilot gate for {job['semantic_id']}")
        if not legacy:
            signal = int(config["legacy_signal_family_id"][1:])
            basis, anchors, expected_endpoint = review_evidence(job["stage"], signal, groups[signal])
            if (gate["basis"], endpoint, [by_id[key]["config"]["legacy_signal_family_id"] for key in sources]) != (
                    basis, expected_endpoint, [f"A{anchor:02}" for anchor in anchors]):
                raise ValueError(f"wrong scientific evidence for {job['semantic_id']}")
        for role, key in controls.items():
            control = by_id[key]
            expected_k = config["clients"] if role == "full" else config["k"]
            if (control["stage"] != "controls" or not same_run_context(job, control)
                    or control["config"]["policy"] != role or control["config"]["k"] != expected_k):
                raise ValueError(f"unmatched {role} control for {job['semantic_id']}")
        for key in sources:
            source = by_id[key]
            expected_stage = "diagnostic" if key in diagnostics else "pilot"
            if (source["stage"] != expected_stage or not same_run_context(job, source)
                    or source["config"]["mechanism"] != config["mechanism"]
                    or source["config"]["k"] != config["k"]):
                raise ValueError(f"unmatched {expected_stage} for {job['semantic_id']}")
        if not config.get("runtime_compatible"):
            decisions[job["id"]] = "runtime_blocked"
            continue
        statuses = []
        for key in sources:
            evidence_key = key if legacy else f"{key}/{endpoint}"
            if evidence_key not in evidence:
                outcome = verified(key)
                references = {role: verified(ref) for role, ref in controls.items()}
                complete = outcome is not None and all(value is not None for value in references.values())
                comparison_observed = None
                if complete and not legacy:
                    try:
                        comparison_observed = observed_comparison(by_id[key], allow_zero=endpoint == "complete")
                    except (OSError, ValueError, TypeError, KeyError, StopIteration):
                        complete = False
                passed = (complete and comparison_observed is not False
                          and (endpoint == "complete" or qualifies(outcome, references, endpoint)))
                evidence[evidence_key] = {
                    "status": ("passed" if passed else "failed") if complete else "missing_verified_evidence",
                    "pilot": outcome, "controls": references, "job_id": key, "endpoint": endpoint,
                    "comparison_observed": comparison_observed,
                }
            statuses.append(evidence[evidence_key]["status"])
        if ("passed" in statuses if legacy else all(status == "passed" for status in statuses)):
            decisions[job["id"]] = "released"
        elif "missing_verified_evidence" in statuses:
            decisions[job["id"]] = "held_missing_evidence"
        else:
            decisions[job["id"]] = "held_failed_gate"
    return decisions, evidence
