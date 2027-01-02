#!/usr/bin/env python3
"""Opt in to periodic caretaker checks through Termux:API JobScheduler."""

import argparse
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOB_ID = "4473927"
MIN_INTERVAL_MINUTES = 15
MAX_INTERVAL_MINUTES = 1440
JOB_SCRIPT = os.path.join(REPO, "tools", "caretaker_scheduled_cycle.sh")


def _run(args, runner=None):
    if runner is None:
        runner = subprocess.run
    scheduler = shutil.which("termux-job-scheduler")
    if not scheduler:
        raise RuntimeError(
            "termux-job-scheduler is unavailable; install Termux:API and its "
            "Termux package before managing the schedule."
        )
    result = runner(
        [scheduler, *args],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(
            f"Termux JobScheduler command failed"
            + (f": {detail}" if detail else ".")
        )
    return result.stdout.strip()


def main(argv=None, runner=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    install = commands.add_parser("install", help="enable periodic local checks")
    install.add_argument(
        "--interval-minutes",
        type=int,
        default=60,
        help="period between checks (15 to 1440; default: 60)",
    )
    commands.add_parser("status", help="show Termux scheduled jobs")
    commands.add_parser("remove", help="remove the caretaker schedule")
    args = parser.parse_args(argv)

    try:
        if args.command == "install":
            if not (
                MIN_INTERVAL_MINUTES
                <= args.interval_minutes
                <= MAX_INTERVAL_MINUTES
            ):
                parser.error(
                    "interval must be between "
                    f"{MIN_INTERVAL_MINUTES} and {MAX_INTERVAL_MINUTES} minutes"
                )
            output = _run(
                [
                    "--job-id", JOB_ID,
                    "--script", JOB_SCRIPT,
                    "--period-ms", str(args.interval_minutes * 60 * 1000),
                    "--persisted", "true",
                ],
                runner,
            )
            print(
                output
                or f"Caretaker schedule enabled every "
                f"{args.interval_minutes} minutes."
            )
        elif args.command == "status":
            print(_run(["--pending"], runner))
        else:
            output = _run(["--cancel", "--job-id", JOB_ID], runner)
            print(output or "Caretaker schedule removed.")
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
