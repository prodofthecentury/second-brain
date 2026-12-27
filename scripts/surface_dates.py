#!/usr/bin/env python3
"""Read-only ISO-date scan of a marked vault copy. Requires --as-of; no wall clock."""
from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_DATE = re.compile(rb"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)")
_AS_OF = re.compile(r"\d{4}-\d{2}-\d{2}")


def _guard():
    spec = importlib.util.spec_from_file_location("measure_laptop_guard", REPO / "tools" / "measure_laptop.py")
    if spec is None or spec.loader is None:
        sys.exit("Refusing: vault-copy guard unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def parse_iso_day(span: bytes) -> date | None:
    try:
        parsed = date.fromisoformat(span.decode("ascii"))
    except (UnicodeError, ValueError):
        return None
    return parsed if parsed.isoformat().encode("ascii") == span else None


def parse_as_of(raw: str) -> date:
    parsed = parse_iso_day(raw.encode("ascii")) if _AS_OF.fullmatch(raw) else None
    if parsed is None:
        sys.exit("Refusing --as-of: not an explicit YYYY-MM-DD date")
    return parsed


def _lines(raw: bytes):
    pos, n = 0, len(raw)
    while pos <= n:
        nl = raw.find(b"\n", pos)
        if nl < 0:
            yield pos, raw[pos:]
            return
        yield pos, raw[pos:nl]
        pos = nl + 1
        if pos == n:
            return


def collect(vault: Path, as_of: date) -> list[tuple[str, str, int, bytes]]:
    found: list[tuple[str, str, int, bytes]] = []
    for path in vault.rglob("*"):
        if not path.is_file() or path.is_symlink() or path.suffix != ".md":
            continue
        raw, rel = path.read_bytes(), path.relative_to(vault).as_posix()
        for start, line in _lines(raw):
            for match in _DATE.finditer(line):
                span = line[match.start(1):match.end(1)]
                parsed = parse_iso_day(span)
                if parsed is None or parsed < as_of:
                    continue
                offset = start + match.start(1)
                if raw[offset:offset + len(span)] == span:
                    found.append((parsed.isoformat(), rel, offset, span))
    found.sort(key=lambda row: (row[0], row[1], row[2]))
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="List explicit ISO dates in a marked vault copy.")
    parser.add_argument("--vault-copy", required=True)
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args(argv)
    as_of = parse_as_of(args.as_of)
    vault = _guard().resolve_vault_copy(args.vault_copy, _guard().live_vault_candidates())
    for day, rel, offset, span in collect(vault, as_of):
        sys.stdout.write(f"{day}\t{rel}\t{offset}\t{span.decode('ascii')}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
