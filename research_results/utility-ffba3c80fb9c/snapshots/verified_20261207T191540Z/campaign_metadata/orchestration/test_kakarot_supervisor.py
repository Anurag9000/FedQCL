import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

MODULE_PATH = Path(__file__).with_name('kakarot_supervisor.py')
spec = importlib.util.spec_from_file_location('kakarot_supervisor_tested', MODULE_PATH)
supervisor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(supervisor)


class AttemptLedgerTests(unittest.TestCase):
    def test_serializes_only_dependency_closure_rows(self):
        rows = {
            'data': {'id': 'data', 'kind': 'generate'},
            'check': {'id': 'check', 'kind': 'validate'},
            'job': {'id': 'job', 'kind': 'train'},
            'other': {'id': 'other', 'kind': 'train'},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'attempt.jsonl'
            supervisor.write_attempt_ledger(path, rows, {'data', 'check', 'job'})
            actual = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual({row['id'] for row in actual}, {'data', 'check', 'job'})
        self.assertEqual(len(actual), 3)

    def test_local_gpu_worker_is_hard_disabled_before_state_or_gpu_access(self):
        self.assertFalse(supervisor.LOCAL_GPU_EXECUTION_ALLOWED)
        with mock.patch.object(supervisor, 'gpu_snapshot', side_effect=AssertionError('GPU accessed')):
            with mock.patch.object(supervisor.coord, 'connect', side_effect=AssertionError('ledger opened')):
                with self.assertRaisesRegex(SystemExit, 'coordinator-only'):
                    supervisor.main()

    def test_local_attempt_entry_points_are_hard_disabled(self):
        with self.assertRaisesRegex(RuntimeError, 'local campaign GPU execution is prohibited'):
            supervisor.attempt_layout({}, None, {}, {}, 0)
        with self.assertRaisesRegex(RuntimeError, 'local campaign GPU execution is prohibited'):
            supervisor.prepare_and_start({}, None, {}, {}, 0)


if __name__ == '__main__':
    unittest.main()
