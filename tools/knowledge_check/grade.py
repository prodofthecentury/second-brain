# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Grade raw knowledge-check answers with code. Not a model, and not a gate."""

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
    build_scorecard,
    grade_rows,
    load_key,
    load_set,
    read_jsonl,
    seal_monitor,
    write_json,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Grade a raw knowledge-check results file.")
    parser.add_argument("--set", dest="set_dir", type=Path, required=True)
    parser.add_argument("--key", dest="key_path", type=Path, required=True)
    parser.add_argument("--raw", dest="raw_path", type=Path, required=True)
    parser.add_argument("--out", dest="out_dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        loaded = load_set(args.set_dir)
        key, _ = load_key(args.key_path)
        graded = grade_rows(read_jsonl(args.raw_path), loaded, key)
    except (CheckError, KeyError, json.JSONDecodeError) as exc:
        print(f"UNVERIFIED. Not a release gate. Grade refused: {exc}", file=sys.stderr)
        return 2
    args.out_dir.mkdir(parents=True, exist_ok=True)
    grades_path = args.out_dir / "grades.jsonl"
    grades_path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in graded), encoding="utf-8")
    card = build_scorecard(
        graded,
        dataset={"seed_sha256": loaded["seed_sha256"], "questions_sha256": loaded["questions_sha256"]},
        drops=None,
        agreement_report=None,
    )
    write_json(args.out_dir / "scorecard.json", seal_monitor(card))
    print(card["summary"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
