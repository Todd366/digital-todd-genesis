import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest.mock import patch

from tools import caretaker_schedule, caretaker_scheduled_cycle


class CaretakerSchedulerTests(unittest.TestCase):
    def test_install_registers_a_persisted_periodic_read_local_job(self):
        completed = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        with patch("tools.caretaker_schedule.shutil.which",
                   return_value="/termux/bin/termux-job-scheduler"), \
             patch("tools.caretaker_schedule.subprocess.run",
                   return_value=completed) as run, \
             redirect_stdout(StringIO()):
            result = caretaker_schedule.main(["install", "--interval-minutes", "60"])

        self.assertEqual(result, 0)
        command = run.call_args.args[0]
        self.assertIn("--script", command)
        self.assertIn(caretaker_schedule.JOB_SCRIPT, command)
        self.assertIn("--persisted", command)
        self.assertIn("true", command)
        self.assertEqual(command[command.index("--period-ms") + 1], "3600000")

    def test_install_rejects_intervals_below_android_minimum(self):
        with patch("tools.caretaker_schedule.shutil.which",
                   return_value="/termux/bin/termux-job-scheduler"), \
             patch("tools.caretaker_schedule.subprocess.run") as run, \
             redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as raised:
                caretaker_schedule.main(["install", "--interval-minutes", "14"])

        self.assertEqual(raised.exception.code, 2)
        run.assert_not_called()

    def test_remove_targets_only_the_caretaker_job(self):
        completed = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        with patch("tools.caretaker_schedule.shutil.which",
                   return_value="/termux/bin/termux-job-scheduler"), \
             patch("tools.caretaker_schedule.subprocess.run",
                   return_value=completed) as run, \
             redirect_stdout(StringIO()):
            result = caretaker_schedule.main(["remove"])

        self.assertEqual(result, 0)
        self.assertEqual(
            run.call_args.args[0][-2:],
            ["--job-id", caretaker_schedule.JOB_ID],
        )
        self.assertIn("--cancel", run.call_args.args[0])

    def test_scheduler_failure_is_reported(self):
        failed = subprocess.CompletedProcess(
            [], 1, stdout="", stderr="Termux:API is not connected"
        )
        with patch("tools.caretaker_schedule.shutil.which",
                   return_value="/termux/bin/termux-job-scheduler"), \
             patch("tools.caretaker_schedule.subprocess.run", return_value=failed), \
             patch("sys.stderr") as stderr:
            result = caretaker_schedule.main(["status"])

        self.assertEqual(result, 1)
        self.assertEqual(
            "".join(call.args[0] for call in stderr.write.call_args_list),
            "Termux JobScheduler command failed: Termux:API is not connected\n",
        )

    def test_scheduled_cycle_help_does_not_run_a_cycle(self):
        with patch("tools.caretaker_scheduled_cycle.CaretakerCycle") as cycle, \
             redirect_stdout(StringIO()):
            with self.assertRaises(SystemExit) as raised:
                caretaker_scheduled_cycle.main(["--help"])

        self.assertEqual(raised.exception.code, 0)
        cycle.assert_not_called()


if __name__ == "__main__":
    unittest.main()
