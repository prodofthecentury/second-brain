"""Mutant check for the hardware-probe cache tests (PR #104 round 1, Risk Gate GO-WITH-CHANGES).

Run from the repo root: uv run --frozen python buildlog/measurements/step1-num-ctx-chat-v2-probe-cache-mutants.py
Each mutant is applied to scripts/streaming_chat.py in a detached worktree of HEAD (the
main working tree is never edited), then the two probe test classes run there. A mutant is
"caught" when the tests fail. The unmutated code runs before the mutants and again after the
file is restored. Exit 0 only if both unmutated runs pass and every mutant is caught.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = "scripts/streaming_chat.py"
TESTS = (
    "scripts.speed_restore_tests.HardwareProbeCacheTests",
    "scripts.speed_restore_tests.HardwareProbeFailureLogTests",
)

PROBE_CALL = "            hw = probe(use_cache=True)\n"
REMEMBER = "        _PROBE_FAILED = (time.monotonic(), probe)\n"
RETRY = (
    "    retry = failed is None or failed[1] is not probe"
    " or time.monotonic() - failed[0] >= HARDWARE_PROFILE_CACHE_TTL_SECONDS\n"
)

MUTANTS = {
    "C1 use_cache=False": (PROBE_CALL, PROBE_CALL.replace("use_cache=True", "use_cache=False")),
    "C2 use_cache dropped (defaults to False)": (PROBE_CALL, PROBE_CALL.replace("use_cache=True", "")),
    "F1 failure not remembered": (REMEMBER, ""),
    "F2 remembered failure ignored (always retry)": (RETRY, "    retry = True\n"),
    "F3 remembered failure never expires": (RETRY, "    retry = failed is None or failed[1] is not probe\n"),
    "F4 success also remembered as a failure": (PROBE_CALL, PROBE_CALL + REMEMBER.replace("        ", "            ", 1)),
    "F5 failure not keyed on the probe": (RETRY, RETRY.replace(" or failed[1] is not probe", "")),
}


def run_tests(tree: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", *TESTS],
        cwd=str(tree),
        capture_output=True,
        text=True,
        timeout=300,
    )
    reasons = [line.strip() for line in proc.stderr.splitlines() if line.startswith(("AssertionError", "FAIL:", "ERROR:"))]
    return proc.returncode, " | ".join(reasons)


def main() -> int:
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    print(f"head {head}")
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "wt"
        subprocess.run(["git", "worktree", "add", "--detach", str(tree), head], cwd=ROOT, check=True, capture_output=True)
        try:
            original = (tree / TARGET).read_text(encoding="utf-8")
            rc, _ = run_tests(tree)
            print(f"baseline (no mutant): rc={rc} {'PASS' if rc == 0 else 'FAIL'}")
            ok &= rc == 0
            for name, (old, new) in MUTANTS.items():
                if original.count(old) != 1:
                    print(f"{name}: NOT APPLIED (anchor count {original.count(old)})")
                    ok = False
                    continue
                (tree / TARGET).write_text(original.replace(old, new), encoding="utf-8")
                rc, reasons = run_tests(tree)
                caught = rc != 0
                print(f"{name}: rc={rc} {'CAUGHT' if caught else 'SURVIVED'}")
                if reasons:
                    print(f"    {reasons}")
                ok &= caught
            (tree / TARGET).write_text(original, encoding="utf-8")
            rc, _ = run_tests(tree)
            print(f"restored (no mutant): rc={rc} {'PASS' if rc == 0 else 'FAIL'}")
            ok &= rc == 0
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=ROOT, check=False, capture_output=True)
    print("RESULT", "all mutants caught" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
