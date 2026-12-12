import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from run_campaign import local_decision_audit_config


class DecisionAuditPathPortabilityTests(unittest.TestCase):
    def test_missing_host_path_uses_local_schedule_without_mutating_config(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            local_schedule = root / 'participation_schedule.json'
            local_schedule.write_text('{"rounds": [1, 2]}\n')
            original = {'sync_count_schedule': '/host-a/home/user/run/participation_schedule.json', 'sync_k': 2}
            resolved = local_decision_audit_config(original, root)
            self.assertEqual(pathlib.Path(resolved['sync_count_schedule']), local_schedule)
            self.assertEqual(resolved['sync_k'], 2)
            self.assertEqual(original['sync_count_schedule'], '/host-a/home/user/run/participation_schedule.json')

    def test_existing_recorded_schedule_remains_authoritative(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            source_schedule = root / 'source.json'
            source_schedule.write_text('{"rounds": [3]}\n')
            (root / 'participation_schedule.json').write_text('{"rounds": [9]}\n')
            original = {'sync_count_schedule': str(source_schedule)}
            resolved = local_decision_audit_config(original, root)
            self.assertIs(resolved, original)
            self.assertEqual(resolved['sync_count_schedule'], str(source_schedule))

    def test_no_count_schedule_is_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            original = {'sync_policy': 'own'}
            self.assertIs(local_decision_audit_config(original, temporary), original)


if __name__ == '__main__':
    unittest.main()
