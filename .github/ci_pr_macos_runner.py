#!/usr/bin/env python3
"""Fail closed unless ci.yml matches the pin except the macOS runner label.

The pinned fingerprint checker hashes ``.github/workflows/ci.yml`` byte for
byte. Pull-request macOS jobs select ``macos-15`` in that file, and the job
proves the delta before it runs the pinned checker. Any other edit fails.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Unique in the pinned workflow. One occurrence, or the compare fails closed.
_RUNS_ON_OLD = (
    b"    runs-on: ${{ (github.event_name != 'pull_request' && "
    b"((matrix.os == 'windows-latest' && vars.SB_WINDOWS_RUNNER) || "
    b"(matrix.os == 'macos-latest' && vars.SB_MACOS_RUNNER) || "
    b"(matrix.os == 'ubuntu-latest' && vars.SB_LINUX_RUNNER))) || matrix.os }}\n"
)
_RUNS_ON_NEW = (
    b"    runs-on: ${{ (github.event_name != 'pull_request' && "
    b"((matrix.os == 'windows-latest' && vars.SB_WINDOWS_RUNNER) || "
    b"(matrix.os == 'macos-latest' && vars.SB_MACOS_RUNNER) || "
    b"(matrix.os == 'ubuntu-latest' && vars.SB_LINUX_RUNNER))) || "
    b"(github.event_name == 'pull_request' && matrix.os == 'macos-latest' && "
    b"'macos-15') || matrix.os }}\n"
)
_CHECK_OLD = b'          bash "$dest/scripts/ci_fingerprint_check.sh" "$base"\n'
_CHECK_NEW = (
    b'          pin_ci="${RUNNER_TEMP}/pin-ci.yml"\n'
    b'          git show "$pin:.github/workflows/ci.yml" > "$pin_ci"\n'
    b"          python3 -m unittest scripts.ci_pr_macos_runner_tests -q\n"
    b'          python3 .github/ci_pr_macos_runner.py "$pin_ci" .github/workflows/ci.yml\n'
    b"          # The runner label is the only accepted ci.yml difference. Restore\n"
    b"          # the pin bytes so the pinned checker still hashes every other path.\n"
    b'          cp "$pin_ci" .github/workflows/ci.yml\n'
    b'          bash "$dest/scripts/ci_fingerprint_check.sh" "$base"\n'
)


def allowed_ci_yml(pin: bytes) -> bytes | None:
    """Return the only ci.yml bytes that may differ from this pin.

    ``None`` means the pin text is not the workflow this allowance knows.
    An identical worktree still passes in ``ci_yml_delta_ok``.
    """
    if pin.count(_RUNS_ON_OLD) != 1 or pin.count(_CHECK_OLD) != 1:
        return None
    if _RUNS_ON_NEW in pin:
        return None
    updated = pin.replace(_RUNS_ON_OLD, _RUNS_ON_NEW, 1).replace(_CHECK_OLD, _CHECK_NEW, 1)
    if updated == pin or updated.count(_RUNS_ON_NEW) != 1 or updated.count(_CHECK_NEW) != 1:
        return None
    return updated


def ci_yml_delta_ok(pin: bytes, current: bytes) -> bool:
    if current == pin:
        return True
    allowed = allowed_ci_yml(pin)
    return allowed is not None and current == allowed


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: ci_pr_macos_runner.py PIN_CI.yml WORKTREE_CI.yml", file=sys.stderr)
        return 2
    pin = Path(argv[1]).read_bytes()
    current = Path(argv[2]).read_bytes()
    if ci_yml_delta_ok(pin, current):
        return 0
    print(
        "PR rewrote .github/workflows/ci.yml beyond the pull-request macos-15 runner label",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
