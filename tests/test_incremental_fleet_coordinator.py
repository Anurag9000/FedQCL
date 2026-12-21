import json
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from incremental_fleet_coordinator import REMOTE_INVENTORY, canonical_row_digest


class IncrementalFleetCoordinatorTests(unittest.TestCase):
    def _write(self, path, root, *, seed=42, python="/usr/bin/python3"):
        row = {
            "id": "job-1", "semantic_id": "suite-run", "stage": "data",
            "kind": "generate", "source_commit": "a" * 40,
            "config": {"seed": seed, "data_root": str(root / "research_data" / "set-a")},
            "command": [python, "scripts/generate.py", "--output",
                        str(root / "research_data" / "set-a")],
            "dependencies": [],
            "artifacts": [str(root / "research_data" / "set-a" / "manifest.json")],
        }
        path.write_text(json.dumps(row, sort_keys=True) + "\n")

    def test_complete_row_digest_ignores_only_host_root_and_python_executable(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            local = base / "local" / "suite.jsonl"
            remote = base / "remote" / "suite.jsonl"
            local_root = base / "kakarot" / "FedQCL_Task"
            remote_root = base / "mtech" / "FedQCL_Task"
            local.parent.mkdir()
            remote.parent.mkdir()
            local_root.mkdir(parents=True)
            remote_root.mkdir(parents=True)
            self._write(local, local_root, python="/usr/bin/python3")
            self._write(remote, remote_root, python="/opt/fedqcl/bin/python")
            self.assertEqual(canonical_row_digest([local], local_root),
                             canonical_row_digest([remote], remote_root))

    def test_complete_row_digest_detects_scientific_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            left_root = base / "left" / "FedQCL_Task"
            right_root = base / "right" / "FedQCL_Task"
            left = base / "left.jsonl"
            right = base / "right.jsonl"
            left_root.mkdir(parents=True)
            right_root.mkdir(parents=True)
            self._write(left, left_root, seed=42)
            self._write(right, right_root, seed=43)
            self.assertNotEqual(canonical_row_digest([left], left_root),
                                canonical_row_digest([right], right_root))

    def test_inventory_is_compatible_with_older_system_python_and_avoids_self_match(self):
        self.assertIn("universal_newlines=True", REMOTE_INVENTORY)
        self.assertIn("split(bytes([0]))", REMOTE_INVENTORY)
        self.assertIn("Path(arg).name=='incremental_fleet_worker.py'", REMOTE_INVENTORY)
        self.assertNotIn("'incremental_fleet_worker.py' in cmd", REMOTE_INVENTORY)


if __name__ == "__main__":
    unittest.main(verbosity=2)
