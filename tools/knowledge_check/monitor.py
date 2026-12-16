# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""One monitoring run: ask, grade, and compare with the previous card.

This is a smoke alarm. It is not a required check and it never marks the
knowledge check verified. Scheduling stays out of this command.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from tools.knowledge_check.checklib import (
    CheckError,
    agreement,
    build_scorecard,
    drop_flag,
    execute_run,
    grade_rows,
    grades_by_mode,
    seal_monitor,
    write_json,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Monitor a fixed knowledge set. Not a release gate.")
    parser.add_argument("--set", dest="set_dir", type=Path, required=True)
    parser.add_argument("--key", dest="key_path", type=Path, required=True)
    parser.add_argument("--out", dest="out_dir", type=Path, required=True)
    parser.add_argument("--previous", type=Path, required=False)
    parser.add_argument("--hand", type=Path, required=False)
    parser.add_argument("--half", choices=("odd", "even"), default="odd")
    args = parser.parse_args(argv)
    try:
        result = execute_run(args.set_dir, args.key_path, args.out_dir)
        graded = grade_rows(result["rows"], result["loaded"], result["key"])
        drops = None
        if args.previous is not None:
            previous = json.loads(args.previous.read_text(encoding="utf-8"))
            drops = {
                mode: drop_flag(grades_by_mode(previous["rows"], mode), grades_by_mode(graded, mode))
                for mode in ("fast", "default")
            }
        report = None
        if args.hand is not None:
            hand = json.loads(args.hand.read_text(encoding="utf-8"))
            if "grades" in hand:
                hand = hand["grades"]
            fast = {row["id"]: row["grade"] for row in grades_by_mode(graded, "fast")}
            report = agreement(hand, fast, result["loaded"]["questions"], args.half)
    except (CheckError, KeyError, json.JSONDecodeError) as exc:
        print(f"UNVERIFIED. Not a release gate. Monitor refused: {exc}", file=sys.stderr)
        return 2
    blocked = "key-only text reached the vault or staging" if result["blocked"] else None
    card = seal_monitor(build_scorecard(
        graded,
        dataset={"seed_sha256": result["seed_sha256"], "questions_sha256": result["questions_sha256"]},
        drops=drops,
        agreement_report=report,
        blocked=blocked,
    ))
    if card["verified"] is not False or card["claim_status"] != "UNVERIFIED" or card["release_gate"] is not False:
        print("UNVERIFIED. Refusing to write a verified scorecard.", file=sys.stderr)
        return 2
    write_json(args.out_dir / "scorecard.json", card)
    print(card["summary"])
    if blocked:
        return 2
    flagged = bool(drops) and any(item["flag"] for item in drops.values())
    bar_failed = bool(report) and not report["t1_bar_met"]
    return 1 if flagged or bar_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
