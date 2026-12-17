import unittest
import subprocess
import sys
import time
from unittest.mock import patch

import experiments.task_il_pdf_six_5seed.dispatch_host as dispatch_host
from experiments.task_il_pdf_six_5seed.dispatch_host import (
    ExistingProcess,
    process_matches_job,
    process_start_ticks,
    vram_fits,
)


class VramAdmission(unittest.TestCase):
    def test_empty_gpu_reserves_candidate_and_margin(self):
        self.assertTrue(vram_fits(4096, [], [], 2048, 1024))
        self.assertFalse(vram_fits(3071, [], [], 2048, 1024))

    def test_only_unobserved_growth_is_reserved(self):
        # A 1.5 GiB active allocation is already reflected in the 4 GiB free
        # reading; reserve only its 0.5 GiB remaining growth to a 2 GiB peak.
        self.assertTrue(vram_fits(3072, [1536], [2048], 2048, 512))
        self.assertFalse(vram_fits(3071, [1536], [2048], 2048, 512))

    def test_multiple_pending_allocations_are_reserved(self):
        self.assertFalse(vram_fits(4096, [0, 512], [2048, 2048], 2048, 512))
        self.assertTrue(vram_fits(6144, [0, 512], [2048, 2048], 2048, 512))


class ProcessAdoption(unittest.TestCase):
    def test_adoption_matches_pid_start_identity_and_logical_run(self):
        process = subprocess.Popen([
            sys.executable, "-c",
            "import time; time.sleep(3) # run_campaign.py",
            "--job-id", "synthetic-run",
        ])
        try:
            ticks = process_start_ticks(process.pid)
            # Popen may return while /proc/cmdline is still transitioning through exec.
            deadline = time.monotonic() + 1.0
            while not process_matches_job(process.pid, ticks, "synthetic-run") and process.poll() is None and time.monotonic() < deadline:
                time.sleep(.01)
            self.assertTrue(process_matches_job(process.pid, ticks, "synthetic-run"))
            self.assertFalse(process_matches_job(process.pid, ticks, "different-run"))
            self.assertFalse(process_matches_job(process.pid, ticks + 1, "synthetic-run"))
            monitor = ExistingProcess(process.pid, ticks, {"id": "synthetic-run"})
            process.terminate()
            process.wait(timeout=5)
            with patch.object(dispatch_host, "valid", return_value=True):
                self.assertEqual(monitor.wait(), 0)
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
