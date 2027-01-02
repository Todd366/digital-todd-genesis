#!/usr/bin/env python3
"""Entry point for one Termux JobScheduler caretaker cycle."""

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from core.caretaker.cycle import CaretakerCycle


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    result = CaretakerCycle().run_once()
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
