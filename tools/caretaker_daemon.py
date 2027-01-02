#!/usr/bin/env python3
"""Run Digital Todd's local caretaker check cycle under an OS supervisor."""

import argparse
import os
import signal
import sys
import threading

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from core.caretaker.cycle import CaretakerCycle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--interval",
        type=int,
        default=int(os.environ.get("DT_CARETAKER_INTERVAL_SECONDS", "3600")),
        help="seconds between local checks (60 to 86400; default: 3600)",
    )
    args = parser.parse_args()
    stop_event = threading.Event()

    def stop(_signum, _frame):
        stop_event.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    CaretakerCycle().run_forever(args.interval, stop_event)


if __name__ == "__main__":
    main()
