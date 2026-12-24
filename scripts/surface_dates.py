#!/usr/bin/env python3
"""Read-only ISO-date scan of a marked vault copy.

Prints at most 5 notes, soonest explicit YYYY-MM-DD on or after --as-of,
then note path. Each line is date, relative path, and byte offset of a span
copied from that note. No model call and no writes.
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CAP = 5
_DATE = re.compile(rb"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)")


def _guard():
    path = REPO / "tools" / "measure_laptop.py"
    spec = importlib.util.spec_from_file_location("measure_laptop_guard", path)
    if spec is None or spec.loader is None:
        sys.exit("Refusing: vault-copy guard unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _day(span: bytes) -> date | None:
    try:
        text = span.decode("ascii")
        parsed = date.fromisoformat(text)
    except (UnicodeError, ValueError):
        return None
    if parsed.isoformat().encode("ascii") != span:
        return None
    return parsed


def collect(vault: Path, as_of: date) -> list[tuple[str, str, int]]:
    found: list[tuple[str, str, int]] = []
    for path in vault.rglob("*"):
        if not path.is_file() or path.is_symlink() or path.suffix != ".md":
            continue
        raw = path.read_bytes()
        rel = path.relative_to(vault).as_posix()
        for match in _DATE.finditer(raw):
            span = match.group(1)
            parsed = _day(span)
            if parsed is None or parsed < as_of:
                continue
            if raw[match.start(1):match.end(1)] != span:
                continue
            found.append((parsed.isoformat(), rel, match.start(1)))
    found.sort()
    return found[:CAP]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="List up to 5 upcoming ISO dates in a marked vault copy.")
    parser.add_argument("--vault-copy", required=True)
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args(argv)
    try:
        as_of = date.fromisoformat(args.as_of)
    except ValueError:
        sys.exit("Refusing --as-of: not an explicit YYYY-MM-DD date")
    if as_of.isoformat() != args.as_of:
        sys.exit("Refusing --as-of: not an explicit YYYY-MM-DD date")
    guard = _guard()
    vault = guard.resolve_vault_copy(args.vault_copy, guard.live_vault_candidates())
    for day, rel, offset in collect(vault, as_of):
        sys.stdout.write(f"{day}\t{rel}\t{offset}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
