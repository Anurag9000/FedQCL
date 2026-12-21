#!/usr/bin/env python3
"""Audit research priority for the existing TASK_ONLY campaign roster."""
import csv
import hashlib
import json
import runpy
from collections import Counter
from pathlib import Path
from jsonl_io import open_jsonl, read_jsonl

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "experiments/signal_operator_tick_2938_m123.jsonl.gz"
OUT = ROOT / "output/audit"
TICK_AUDIT = OUT / "independent_valid_pair_ledger.csv"

# Numbers are stable A-series signal IDs. These choices are prespecified
# scientific judgments; the previous compatibility verdicts are not inputs.
GROUPS = {
    "retention_transfer": "3 4 8 9 62 64 66 80 111 112 113 119 134 135 140 145 146 158 165 190 191 192 193 196 240 241 243 244 245 247 249",
    "learning": "2 7 10 11 14 15 19 20 21 22 23 34 38 39 40 47 48 51 56 63 65 67 81 82 84 85 86 87 88 89 99 103 104 105 106 118 125 126 127 128 147 148 149 150 157 162 163 164 167 168 169 170 171 172 189 198 214 215 216 217 218 219 221 250 252 253 254",
    "representativeness": "1 5 12 13 16 17 18 24 26 28 29 32 35 42 45 50 52 59 60 61 69 70 71 72 73 74 75 76 77 78 79 90 91 92 100 101 107 108 115 116 117 124 136 137 138 139 142 143 151 153 159 160 166 176 177 178 179 180 181 182 183 184 185 186 187 188 194 195 197 199 200 206 207 208 209 210 220 222 223 224 228 229 230 231 232 233 234 237 238 239 242 246",
    "input_nuisance": "30 37 41 53 54 57 58 68 83 109 110 120 121 129 130 131 132 141 152 154 155 161 173 174 175 201 202 203 205 225",
    "architecture_diagnostic": "27 31 36 43 44 46 49 55 95 96 97 98 102 114 122 123 133 156 204 211 212 213 226 227 248",
    "drift_or_reliability": "33 93 94 144 235 236 255 256 257",
    "composition_or_age": "6 25 251",
}
GROUP_REASON = {
    "retention_transfer": "Relevant to retention or transfer, but adds another proxy for a question already covered by the shortlisted direct retention and gradient probes.",
    "learning": "Could describe current learning or model state, but its added prediction of omission harm over simpler loss and gradient probes is unestablished.",
    "representativeness": "May measure heterogeneity beyond differences in class mixture. Compare against label counts and workload before attributing omission harm to feature geometry.",
    "input_nuisance": "This campaign supplies no controlled within-task input or domain intervention. The statistic can vary with sampled images or model response, but routine trajectories cannot establish robustness to that input shift.",
    "architecture_diagnostic": "An internal model diagnostic without a separate architecture or intervention contrast in this campaign. Predictive association with omission harm would need to precede training.",
    "drift_or_reliability": "Use as an offline diagnostic. Within-task label quotas differ across clients but stay fixed apart from integer rounding, and standard comparisons reject reports from different tasks, so this ledger cannot establish task-boundary detection sensitivity.",
    "composition_or_age": "Use for attribution beside an age-matched or class-count control. Current labels are balanced, but replay composition, model age and prediction errors can still vary.",
}
# One operator per initial hypothesis. Alternative operators below are held
# for a targeted sensitivity comparison after their signal clears screening.
PRIMARY = {
    1: ("js", "Fixed-encoder activation histograms test residual sample representativeness; compare against A05 to see if histogram detail earns its cost."),
    2: ("hellinger", "Differences on aligned public prediction rows test functional disagreement on common examples, including seen heads."),
    4: ("bray_curtis", "Relative change in bounded gradient-conflict profiles tests whether retention-relevant disagreement predicts omission harm."),
    5: ("angular", "A compact prototype direction comparison tests whether residual class representation differences predict interchangeability."),
    8: ("angular", "Direction in current and replay gradient sketches tests whether selected clients cover different learning and retention updates."),
    9: ("bray_curtis", "Virtual SGD loss-change profiles test whether measured plasticity and backward transfer predict actual omission costs."),
    14: ("quantile_w1", "Ordered loss quantiles test whether example difficulty adds useful evidence beyond label counts and geometry."),
    112: ("bray_curtis", "Distance on a fixed-probe retention profile tests whether different client histories help predict forgetting after omission."),
    191: ("chordal", "Gradient subspace overlap tests whether second-order interference geometry adds information beyond one gradient direction."),
    243: ("profile_l1", "Aligned held-out loss changes after virtual task steps directly test whether task interference predicts observed omission harm."),
}
CONTROL = {
    6: ("tv", "Replay-composition diagnostic. Isolate current-only counts to measure client label skew separately from replay composition."),
    25: ("bray_curtis", "Replay age diagnostic. Compare against oldest-first selection and log elapsed sync age to separate report value from the scheduler safeguard."),
    251: ("js", "False-alarm diagnostic. Confusion-inferred priors can move even though actual within-task class priors stay fixed."),
    235: ("uncertainty_lcb", "Report reliability diagnostic. Use to measure whether observed effect sizes exceed sampling variation before choosing a selector."),
}
ALTERNATIVES = {
    1: {"w1": "Test whether ordered movement across activation bins adds information over JS."},
    2: {"tv": "Test a bounded L1 probability-row distance against Hellinger on the same anchors."},
    4: {"canberra": "Test sensitivity to near-zero task risk coordinates against Bray–Curtis."},
    5: {"bray_curtis": "Test whether magnitude adds signal beyond angular prototype direction."},
    8: {"bray_curtis": "Test whether retaining gradient magnitude improves on angular comparisons."},
    9: {"canberra": "Test whether small loss-change coordinates should receive more relative weight."},
    14: {"js": "Test probability-bin differences against ordered quantile movement. This also changes the descriptor."},
    112: {"canberra": "Test sensitivity to fractional changes in small retention coordinates."},
    191: {"principal_angles": "Test a different summary of the same principal-angle geometry after the chordal pilot."},
    243: {"bray_curtis": "Test scale-normalized loss-change distance only if the native view retains the same task effects."},
}
MECHANISM = {
    "M1": "Compares with the client's last synchronized report. Quantify reference misses and separate the score from elapsed sync age.",
    "M2": "Compares with the delivered server report aggregate. Quantify reference age, support and availability after boundaries. A descriptor centroid need not equal a pooled estimator.",
    "M3": "Scores representativeness of current client reports centrally. The facility objective preserves report coverage, but has no direct preference for lower forgetting or better updates.",
}
DISPOSITION_ORDER = (
    "PILOT", "DIAGNOSTIC", "FOLLOW_UP", "OFFLINE_ONLY",
    "DEFER_OPERATOR", "DEFER_SIGNAL", "OUT_OF_SCOPE",
)
STAGES = {name: name.lower().replace("_", "-") for name in DISPOSITION_ORDER}
CONDITIONS = {
    4: "Starts yielding past-task evidence after task 1. Compare at matched model versions before attributing gradient differences to data or replay.",
    8: "Track model versions separately for current and replay gradients. Angular distance deliberately discards gradient magnitude.",
    9: "Check sign and magnitude of held-out improvement separately. A large distance can indicate helpful or harmful change.",
    112: "Project task-level retention and probe accuracy separately. A large distance can reflect different model ages or prior peaks.",
    191: "Check common coordinates, effective rank, task availability and support before attributing differences to subspace interference.",
    243: "Check that signed effects and relevant task blocks survive the adapter. Track virtual probe cost and matched model state.",
}


def classify(index, operator, group):
    if index == 67 and operator in {
        "mahalanobis", "shrinkage_mahalanobis", "standardized_max", "standardized_rms",
    }:
        return "OUT_OF_SCOPE", (
            "Model Fisher reports have exactly zero expected score mean. "
            "This mean-displacement operator returns zero even for different Fisher covariances."
        ), ""
    if index in PRIMARY and operator == PRIMARY[index][0]:
        return "PILOT", PRIMARY[index][1], CONDITIONS.get(index, "")
    if index in CONTROL and operator == CONTROL[index][0]:
        return "DIAGNOSTIC", CONTROL[index][1], ""
    if operator in ALTERNATIVES.get(index, {}):
        return "FOLLOW_UP", ALTERNATIVES[index][operator], "Require measured gain over the first operator with the same signal and mechanism."
    if index in PRIMARY or index in CONTROL:
        preferred = (PRIMARY.get(index) or CONTROL[index])[0]
        return "DEFER_OPERATOR", (
            f"{operator} has no separately specified hypothesis for this signal under TASK_ONLY. "
            f"Use {preferred} first and require incremental evidence on comparable reports."
        ), ""
    if group == "input_nuisance" or group == "architecture_diagnostic":
        return "OUT_OF_SCOPE", GROUP_REASON[group], ""
    if group in {"drift_or_reliability", "composition_or_age"}:
        return "OFFLINE_ONLY", GROUP_REASON[group], ""
    return "DEFER_SIGNAL", GROUP_REASON[group], ""


def signal_groups():
    groups = {}
    for group, numbers in GROUPS.items():
        for value in map(int, numbers.split()):
            if value in groups:
                raise ValueError(f"duplicate signal classification for A{value:02}")
            groups[value] = group
    if set(groups) != set(range(1, 258)):
        raise ValueError(f"unclassified signal IDs: {sorted(set(range(1, 258)) - groups.keys())}")
    return groups


def campaign_ticks():
    """Return the scientific roster used by the four incremental campaigns."""
    with TICK_AUDIT.open(newline="", encoding="utf-8-sig") as stream:
        ticks = list(csv.DictReader(stream))
    keys = {(row["signal_id"], row["operator"]) for row in ticks}
    if len(ticks) != 2938 or len(keys) != len(ticks) or any(
        row["verdict"] != "TICK" for row in ticks
    ):
        raise ValueError(f"expected 2,938 unique TICK pairs in {TICK_AUDIT}")
    groups = signal_groups()
    retained = []
    for row in ticks:
        index = int(row["signal_id"][1:])
        disposition, _, _ = classify(index, row["operator"], groups[index])
        if disposition != "OUT_OF_SCOPE":
            retained.append(row)
    return retained


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    groups = signal_groups()
    descriptions = {
        r["id"]: r["description"]
        for r in runpy.run_path(str(ROOT / "system/flcore/sync/research_registry.py"))["RESEARCH"]
    }
    rows = []
    for job in read_jsonl(LEDGER):
        config = job["config"]
        if "comparison_tick_id" not in config:
            continue
        if config["setting_id"] != "TASK_ONLY":
            raise ValueError("audit applies only to the task-only stream")
        signal_id = config["legacy_signal_family_id"]
        index = int(signal_id[1:])
        operator = config["comparison_operator"]
        method = config["mechanism"]
        group = groups[index]
        verdict, reason, condition = classify(index, operator, group)
        rows.append({
            "job_id": job["id"], "experiment_id": job["semantic_id"],
            "selector": config["legacy_selector_id"], "signal_id": signal_id,
            "signal": config["signal"], "observable": descriptions.get(signal_id, config["signal"]),
            "operator": operator, "mechanism": method, "k": config["k"], "signal_group": group,
            "scientific_disposition": verdict,
            "suite_order": job["suite_order"],
            "runtime_registry_supported": config["runtime_compatible"],
            "reason": reason, "mechanism_limit": MECHANISM[method], "additional_condition": condition,
        })
    ks = json.loads((ROOT / "configs/sync/settings/TASK_ONLY.json").read_text())["selection_ks"]
    triples = {(r["signal_id"], r["operator"], r["mechanism"], r["k"]) for r in rows}
    pairs = {(r["signal_id"], r["operator"]) for r in rows}
    expected = {(r["signal_id"], r["operator"]) for r in campaign_ticks()}
    if len(rows) != len(triples) or pairs != expected or triples != {(*p, m, k) for p in pairs for m in MECHANISM for k in ks}:
        raise ValueError("expected the complete, unique in-scope campaign roster")
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / f"task_only_research_audit_{len(rows)}.csv", rows)
    write_csv(OUT / "task_only_research_shortlist.csv",
              [r for r in rows if r["scientific_disposition"] in {"PILOT", "DIAGNOSTIC", "FOLLOW_UP"}])
    counts = Counter(row["scientific_disposition"] for row in rows)
    supported = Counter(row["scientific_disposition"] for row in rows if row["runtime_registry_supported"])
    ledger_hash = hashlib.sha256()
    with open_jsonl(LEDGER, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            ledger_hash.update(chunk)
    summary = {"ledger_sha256": ledger_hash.hexdigest(), "jobs": len(rows),
               "pairs": len(pairs), "selection_ks": ks, "dispositions": {k: {"jobs": v, "registered": supported[k]}
                                                     for k, v in sorted(counts.items())}}
    (OUT / "task_only_research_audit_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
