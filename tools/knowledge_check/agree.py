# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Compare bot grades with hand grades on one half of the set.

A met bar is not verification and is not a release gate. Missing hand grades
are NOT MEASURED.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from tools.knowledge_check.checklib import CheckError, agreement, load_set


def _bot_grades(path: Path, mode: str) -> dict[str, str]:
    grades: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("mode", mode) == mode:
            grades[str(row["id"])] = str(row["grade"])
    return grades


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score agreement with hand grades.")
    parser.add_argument("--set", dest="set_dir", type=Path, required=True)
    parser.add_argument("--grades", type=Path, required=True)
    parser.add_argument("--hand", type=Path, required=False)
    parser.add_argument("--half", choices=("odd", "even"), default="odd")
    parser.add_argument("--mode", choices=("fast", "default"), default="fast")
    args = parser.parse_args(argv)
    if args.hand is None:
        print("UNVERIFIED. Not a release gate. Hand-grade agreement: NOT MEASURED.")
        return 0
    try:
        loaded = load_set(args.set_dir)
        hand = json.loads(args.hand.read_text(encoding="utf-8"))
        if "grades" in hand:
            hand = hand["grades"]
        report = agreement(hand, _bot_grades(args.grades, args.mode), loaded["questions"], args.half)
    except (CheckError, KeyError, json.JSONDecodeError) as exc:
        print(f"UNVERIFIED. Not a release gate. Agree refused: {exc}", file=sys.stderr)
        return 2
    print(
        "UNVERIFIED. Monitoring only. Not a release gate. "
        f"half {report['half']}: agreement {report['agreement']:.3f}, "
        f"kappa {report['kappa']:.3f}, over_credit {report['over_credit']}, "
        f"n {report['n']}, t1_bar_met {report['t1_bar_met']}."
    )
    return 0 if report["t1_bar_met"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
