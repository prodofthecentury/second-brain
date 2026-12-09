"""Mutant check for the hardware-probe failure log (card H-20261209-step1-num-ctx-chat-v2, gate G1).

Run from the repo root: uv run --frozen python buildlog/measurements/step1-num-ctx-chat-v2-mutants.py
Each mutant is applied to scripts/streaming_chat.py in a detached worktree of HEAD (the
main working tree is never edited), then HardwareProbeFailureLogTests runs there.
A mutant is "caught" when the tests fail. Exit 0 only if the unmutated code passes and
every mutant is caught.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = "scripts/streaming_chat.py"
TESTS = "scripts.speed_restore_tests.HardwareProbeFailureLogTests"

LOG_CALL = """        _LOG.warning(
            "hardware profile probe failed (%s); using fallback Ollama runtime options",
            type(exc).__name__,
        )
"""
SUCCESS_LINE = "    options: dict[str, Any] = dict(recommended_ollama_runtime_options(hw, model_name=model_name))\n"

MUTANTS = {
    "M1 log call removed": (LOG_CALL, ""),
    "M2 level INFO instead of WARNING": (LOG_CALL, LOG_CALL.replace("_LOG.warning(", "_LOG.info(")),
    "M3 level DEBUG instead of WARNING": (LOG_CALL, LOG_CALL.replace("_LOG.warning(", "_LOG.debug(")),
    "M4 exception message instead of type": (LOG_CALL, LOG_CALL.replace("type(exc).__name__", "str(exc)")),
    "M5 traceback attached (exc_info)": (LOG_CALL, LOG_CALL.replace("type(exc).__name__,", "type(exc).__name__,\n            exc_info=True,")),
    "M6 logged twice": (LOG_CALL, LOG_CALL + LOG_CALL),
    "M7 other logger name": (LOG_CALL, LOG_CALL.replace("_LOG.warning(", "logging.getLogger('other').warning(")),
    "M8 fallback dropped (re-raise)": (LOG_CALL, LOG_CALL + "        raise\n"),
    "M9 warning also on success": (SUCCESS_LINE, SUCCESS_LINE + "    _LOG.warning('hardware profile probe failed (none)')\n"),
}


def run_tests(tree: Path) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", TESTS],
        cwd=str(tree),
        capture_output=True,
        text=True,
        timeout=300,
    )
    reasons = [line.strip() for line in proc.stderr.splitlines() if line.startswith(("AssertionError", "RuntimeError", "FAIL:", "ERROR:"))]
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
        finally:
            subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=ROOT, check=False, capture_output=True)
    print("RESULT", "all mutants caught" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
