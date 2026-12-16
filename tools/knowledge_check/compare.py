# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Compare two knowledge-check scorecards. A drop flag exits non-zero.

The flag is a monitoring alarm. It does not approve or block a release,
because this command is not wired into CI.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from tools.knowledge_check.checklib import CheckError, drop_flag, grades_by_mode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Flag a drop against the previous scorecard.")
    parser.add_argument("--current", type=Path, required=True)
    parser.add_argument("--previous", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        current = json.loads(args.current.read_text(encoding="utf-8"))
        previous = json.loads(args.previous.read_text(encoding="utf-8"))
        reports = {}
        for mode in ("fast", "default"):
            reports[mode] = drop_flag(grades_by_mode(previous["rows"], mode), grades_by_mode(current["rows"], mode))
    except (CheckError, KeyError, json.JSONDecodeError) as exc:
        print(f"UNVERIFIED. Not a release gate. Compare refused: {exc}", file=sys.stderr)
        return 2
    flagged = [mode for mode, report in reports.items() if report["flag"]]
    print("UNVERIFIED. Monitoring only. Not a release gate.")
    for mode, report in reports.items():
        print(
            f"{mode}: Right {report['right_previous']} -> {report['right_current']}, "
            f"made up {report['made_up_previous']} -> {report['made_up_current']}, "
            f"p_right {report['p_right']:.4f}, p_made_up {report['p_made_up']:.4f}, "
            f"flag {report['flag']}"
        )
    return 1 if flagged else 0


if __name__ == "__main__":
    raise SystemExit(main())
