#!/usr/bin/env python3
"""Show the BGM render budget.

    python <skill>/scripts/resources.py [--dir DIR] [--json]

Prints the detected cgroup/host memory, CPU, disk, and the longest cue that
fits with the backend reserve.  `pipeline.py render` enforces the same budget.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _resources  # noqa: E402


if __name__ == "__main__":
    sys.exit(_resources.main())
