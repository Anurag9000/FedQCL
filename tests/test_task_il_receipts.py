import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = (Path(__file__).resolve().parents[1]
               / "experiments" / "task_il_pdf_six_5seed"
               / "write_verification_receipts.py")
SPEC = importlib.util.spec_from_file_location("task_il_receipts", MODULE_PATH)
RECEIPTS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RECEIPTS)


class ScheduleRoundCountTests(unittest.TestCase):
    def test_declared_integer_round_count(self):
        self.assertEqual(RECEIPTS.schedule_round_count({"rounds": 125}), 125)

    def test_legacy_round_list(self):
        self.assertEqual(RECEIPTS.schedule_round_count({"rounds": [0, 1, 2]}), 3)

    def test_selected_list_fallback(self):
        self.assertEqual(RECEIPTS.schedule_round_count({"selected": [[0], [1]]}), 2)

    def test_missing_or_invalid_count(self):
        self.assertIsNone(RECEIPTS.schedule_round_count({}))
        self.assertIsNone(RECEIPTS.schedule_round_count({"rounds": True}))


if __name__ == "__main__":
    unittest.main()
