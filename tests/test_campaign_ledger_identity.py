import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from campaign_ledger_identity import preserve_logical_ids
from run_campaign import select_jobs


class CampaignLedgerIdentityTests(unittest.TestCase):
    def rows(self):
        return [
            {"id": "new-data", "semantic_id": "data", "stage": "data", "kind": "generate",
             "config": {"seed": 42}, "command": ["python", "generate", "--output",
                                                    "/new/research_data/data"],
             "dependencies": []},
            {"id": "new-run", "semantic_id": "run", "stage": "controls", "kind": "train",
             "config": {"seed": 42, "k": 3,
                        "pilot_gate": {"controls": {"random": "new-data"},
                                       "pilots": ["new-data"]},
                        "offline_source": "/new/result-root/data/rounds.jsonl"},
             "command": ["python", "train", "--sync-output",
                         "/new/research_results/result-root/run", "--sync-k", "3"],
             "dependencies": ["new-data"]},
        ]

    def test_rebuild_preserves_ids_and_remaps_dependencies(self):
        jobs = self.rows()
        previous = copy.deepcopy(jobs)
        previous[0]["id"] = "old-data"
        previous[1]["id"] = "old-run"
        previous[1]["dependencies"] = ["old-data"]
        previous[1]["config"]["pilot_gate"]["controls"]["random"] = "old-data"
        previous[1]["config"]["pilot_gate"]["pilots"] = ["old-data"]
        previous[1]["config"]["offline_source"] = "/old/result-root/data/rounds.jsonl"
        previous[0]["command"][3] = "/old/research_data/data"
        previous[1]["command"][3] = "/old/research_results/result-root/run"
        result = preserve_logical_ids(jobs, previous)
        self.assertEqual([row["id"] for row in result], ["old-data", "old-run"])
        self.assertEqual(result[1]["dependencies"], ["old-data"])
        self.assertEqual(result[1]["config"]["pilot_gate"]["controls"]["random"], "old-data")

    def test_rebuild_ignores_host_python_executable_path(self):
        jobs = self.rows()
        previous = copy.deepcopy(jobs)
        previous[0]["id"] = "old-data"
        previous[1]["id"] = "old-run"
        previous[1]["dependencies"] = ["old-data"]
        previous[1]["config"]["pilot_gate"]["controls"]["random"] = "old-data"
        previous[1]["config"]["pilot_gate"]["pilots"] = ["old-data"]
        previous[1]["config"]["offline_source"] = "/old/result-root/data/rounds.jsonl"
        previous[0]["command"][0] = "/home/runner/.venv/bin/python3.12"
        previous[1]["command"][0] = "/home/runner/.venv/bin/python3.12"
        jobs[0]["command"][0] = "/usr/bin/python3"
        jobs[1]["command"][0] = "/usr/bin/python3"
        previous[0]["command"][3] = "/old/research_data/data"
        previous[1]["command"][3] = "/old/research_results/result-root/run"
        result = preserve_logical_ids(jobs, previous)
        self.assertEqual([row["id"] for row in result], ["old-data", "old-run"])

    def test_rebuild_ignores_host_checkout_root_paths(self):
        jobs = self.rows()
        previous = copy.deepcopy(jobs)
        previous[0]["id"] = "old-data"
        previous[1]["id"] = "old-run"
        previous[1]["dependencies"] = ["old-data"]
        previous[1]["config"]["pilot_gate"]["controls"]["random"] = "old-data"
        previous[1]["config"]["pilot_gate"]["pilots"] = ["old-data"]
        jobs[0]["config"]["data_root"] = "/home/mtech/Projects/FedQCL_Task/research_data/data"
        previous[0]["config"]["data_root"] = "/home/kakarot/Projects/Untapped/FedQCL_Task/research_data/data"
        jobs[0]["command"][-1] = "/home/mtech/Projects/FedQCL_Task/configs/stream.json"
        previous[0]["command"][-1] = "/home/kakarot/Projects/Untapped/FedQCL_Task/configs/stream.json"
        result = preserve_logical_ids(jobs, previous)
        self.assertEqual([row["id"] for row in result], ["old-data", "old-run"])

    def test_rebuild_rejects_changed_embedded_dependency_identity(self):
        jobs = self.rows()
        previous = copy.deepcopy(jobs)
        previous[1]["config"]["pilot_gate"]["controls"]["random"] = "different-run"
        with self.assertRaisesRegex(ValueError, "scientific row changed"):
            preserve_logical_ids(jobs, previous)

    def test_rebuild_rejects_scientific_command_change(self):
        jobs = self.rows()
        previous = copy.deepcopy(jobs)
        previous[1]["command"][-1] = "5"
        with self.assertRaisesRegex(ValueError, "scientific row changed"):
            preserve_logical_ids(jobs, previous)

    def test_rebuild_rejects_scientific_config_change(self):
        jobs = self.rows()
        previous = copy.deepcopy(jobs)
        previous[1]["config"]["k"] = 5
        with self.assertRaisesRegex(ValueError, "scientific row changed"):
            preserve_logical_ids(jobs, previous)

    def test_rebuild_rejects_changed_run_set(self):
        previous = self.rows()
        with self.assertRaisesRegex(ValueError, "campaign run set changed"):
            preserve_logical_ids(previous[:1], previous)

    def test_release_filter_keeps_only_approved_jobs_and_dependencies(self):
        jobs = [
            {"id": "data", "dependencies": [], "stage": "data", "kind": "generate"},
            {"id": "pilot", "dependencies": ["data"], "stage": "pilot", "kind": "train"},
            {"id": "held-a", "dependencies": ["pilot"], "stage": "follow-up", "kind": "train"},
            {"id": "held-b", "dependencies": ["pilot"], "stage": "follow-up", "kind": "train"},
        ]
        selected = select_jobs(jobs, ["follow-up"], None, released_ids={"held-b"})
        self.assertEqual([row["id"] for row in selected], ["data", "pilot", "held-b"])


if __name__ == "__main__":
    unittest.main()
