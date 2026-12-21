import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from incremental_pilot_gate import qualifies, screen
from campaign_participation import wire_review
from audit_task_only_tick_campaign import campaign_ticks
from run_campaign import artifact_digests, select_jobs


class PilotGateTests(unittest.TestCase):
    def test_campaign_excludes_degenerate_fisher_mean_comparisons(self):
        operators = {row["operator"] for row in campaign_ticks() if row["signal_id"] == "A67"}
        self.assertTrue({"gaussian_kl", "gaussian_jeffreys", "gaussian_ot"} <= operators)
        self.assertTrue(operators.isdisjoint({
            "mahalanobis", "shrinkage_mahalanobis", "standardized_max", "standardized_rms",
        }))

    def test_gate_and_dependency_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            common = {"setting_id": "fixture", "training_seed": 42, "clients": 10,
                      "k": 3, "mechanism": "M1", "stream_spec_sha256": "fixture-stream"}
            controls = {role: role for role in ("random", "oldest", "full")}
            gate = {"version": 1, "basis": "same_signal", "pilots": ["pilot"], "controls": controls}
            jobs, state = [], {}

            def add(key, stage, metrics=None, **extra):
                path = root / key / "final_summary.json"
                dependencies = list(controls.values()) if stage == "pilot" else (
                    [*controls.values(), "pilot"] if stage == "follow-up" else [])
                job = {"id": key, "semantic_id": key, "stage": stage, "kind": "train",
                       "dependencies": dependencies, "artifacts": [str(path)],
                       "config": {**common, **extra}}
                jobs.append(job)
                if metrics:
                    path.parent.mkdir()
                    accuracy, forgetting, size = metrics
                    path.write_text(json.dumps({"evaluation_split": "validation",
                                                "average_accuracy": accuracy,
                                                "average_forgetting": forgetting, "total_bytes": size}))
                    state[key] = {"status": "completed", "artifact_sha256": artifact_digests(job),
                                  "dependency_artifacts": {
                                      ref: state[ref]["artifact_sha256"] for ref in dependencies}}

            add("random", "controls", (.55, .04, 100), policy="random")
            add("oldest", "controls", (.56, .05, 101), policy="oldest")
            add("full", "controls", (.61, .04, 200), policy="full", k=10)
            add("pilot", "pilot", (.57, .04, 110), policy="own")
            add("ready", "follow-up", pilot_gate=gate, runtime_compatible=True)
            add("blocked", "follow-up", pilot_gate=gate, runtime_compatible=False)
            valid = lambda job: all(Path(path).is_file() for path in job["artifacts"])
            statuses, evidence = screen(jobs, state, valid, artifact_digests)
            self.assertEqual(statuses, {"ready": "released", "blocked": "runtime_blocked"})
            self.assertEqual(evidence["pilot"]["status"], "passed")
            closure = select_jobs(jobs, None, None, released_ids={"ready"})
            self.assertEqual([job["id"] for job in closure], ["random", "oldest", "full", "pilot", "ready"])
            state["pilot"]["artifact_sha256"] = {}
            statuses, _ = screen(jobs, state, valid, artifact_digests)
            self.assertEqual(statuses["ready"], "held_missing_evidence")

    def test_worse_forgetting_and_no_byte_saving_fail(self):
        partial = {"accuracy": .55, "forgetting": .02, "bytes": 100}
        full = {**partial, "bytes": 150}
        controls = {"random": partial, "oldest": partial, "full": full}
        self.assertFalse(qualifies({**partial, "accuracy": .60, "forgetting": .03}, controls))
        self.assertFalse(qualifies({**partial, "accuracy": .60, "bytes": 150}, controls))
        self.assertFalse(qualifies(partial, controls))

    def test_screening_margins_and_common_endpoint(self):
        pilot = {"accuracy": .55, "forgetting": .03, "bytes": 100}
        controls = {"full": {"bytes": 200},
                    "random": {"accuracy": .545, "forgetting": .028, "bytes": 90},
                    "oldest": {"accuracy": .551, "forgetting": .035, "bytes": 90}}
        self.assertFalse(qualifies(pilot, controls, "either"))
        controls["oldest"]["accuracy"] = .545
        self.assertTrue(qualifies(pilot, controls, "accuracy"))
        self.assertFalse(qualifies(pilot, controls, "forgetting"))
        controls["random"]["forgetting"] = .0274
        self.assertFalse(qualifies(pilot, controls, "accuracy"))

    def test_all_matched_pilots_and_diagnostic_predecessor(self):
        with tempfile.TemporaryDirectory() as directory:
            jobs, state = [], {}

            def add(key, stage, signal, policy, k=3, accuracy=.55, distance=.1):
                root = Path(directory) / key
                root.mkdir()
                summary, decisions = root / "final_summary.json", root / "decisions.jsonl"
                summary.write_text(json.dumps({
                    "evaluation_split": "validation", "average_accuracy": accuracy,
                    "average_forgetting": .03, "total_bytes": 200 if k == 10 else 100,
                }))
                decisions.write_text(json.dumps({"round": 1, "scores": {"0": distance}}) + "\n")
                job = {"id": key, "semantic_id": key, "stage": stage, "dependencies": [],
                       "artifacts": [str(summary), str(decisions)],
                       "config": {"setting_id": "fixture", "training_seed": 42, "clients": 10,
                                  "stream_spec_sha256": "fixture", "k": k, "mechanism": "M1",
                                  "legacy_signal_family_id": signal, "policy": policy,
                                  "runtime_compatible": True}}
                jobs.append(job)
                state[key] = {"status": "completed", "artifact_sha256": artifact_digests(job),
                              "dependency_artifacts": {}}
                return job

            add("random", "controls", None, "random")
            add("oldest", "controls", None, "oldest")
            add("full", "controls", None, "full", k=10)
            pilot = add("activation", "pilot", "A01", "own", accuracy=.56)
            add("prototypes", "pilot", "A05", "own", accuracy=.56)
            add("composition", "diagnostic", "A06", "own", distance=0)
            held = add("joint", "defer-signal", "A12", "own")
            diagnostic = add("composition_alt", "defer-operator", "A06", "own")
            wire_review(jobs)
            self.assertEqual(held["config"]["pilot_gate"]["pilots"], ["activation", "prototypes"])
            self.assertEqual(diagnostic["config"]["pilot_gate"]["diagnostics"], ["composition"])

            valid = lambda job: all(Path(path).is_file() for path in job["artifacts"])
            statuses, _ = screen(jobs, state, valid, artifact_digests)
            self.assertEqual(statuses, {"joint": "released", "composition_alt": "released"})
            trace = Path(pilot["artifacts"][1])
            trace.write_text(json.dumps({"round": 1, "scores": {"0": None}}) + "\n")
            state["activation"]["artifact_sha256"] = artifact_digests(pilot)
            statuses, _ = screen(jobs, state, valid, artifact_digests)
            self.assertEqual(statuses["joint"], "held_failed_gate")
            del state["activation"]
            statuses, _ = screen(jobs, state, valid, artifact_digests)
            self.assertEqual(statuses["joint"], "held_missing_evidence")


if __name__ == "__main__":
    unittest.main()
