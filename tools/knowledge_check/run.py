# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Run the knowledge check and write raw answers. Not a release gate.

    python tools/knowledge_check/run.py --set <dir> --key <key.json> --out <dir>

The set and the key stay outside the vault. This command does not grade and
does not mark anything verified.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from tools.knowledge_check.checklib import CheckError, execute_run, write_json


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ask the fixed set in a fresh temp vault.")
    parser.add_argument("--set", dest="set_dir", type=Path, required=True)
    parser.add_argument("--key", dest="key_path", type=Path, required=True)
    parser.add_argument("--out", dest="out_dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = execute_run(args.set_dir, args.key_path, args.out_dir)
    except CheckError as exc:
        print(f"UNVERIFIED. Not a release gate. Run refused: {exc}", file=sys.stderr)
        return 2
    write_json(args.out_dir / "run.json", {
        "role": "monitor",
        "release_gate": False,
        "claim_status": "UNVERIFIED",
        "verified": False,
        "seed_sha256": result["seed_sha256"],
        "questions_sha256": result["questions_sha256"],
        "blocked": result["blocked"],
        "rows": len(result["rows"]),
    })
    print(
        "UNVERIFIED. Monitoring only. Not a release gate. "
        f"Wrote {len(result['rows'])} raw rows. "
        + ("Key-only text was found in the vault." if result["blocked"] else "Key scan found 0 hits.")
    )
    return 2 if result["blocked"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
