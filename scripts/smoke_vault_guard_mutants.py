"""Inject one fault per refusal and re-run the family suite. Worktree is not edited."""
from __future__ import annotations
import os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITE = "scripts.smoke_vault_guard_tests.UnmarkedAndEqualVaultTests.test_generated_family_in_both_sympy_modes"
MUTANTS = (
    ("unmarked", 'return "unmarked"  # UNMARKED-VAULT\n', "return None  # UNMARKED-VAULT\n"),
    ("equal-pointer", 'return "equal-pointer"  # EQUAL-POINTER\n', "return None  # EQUAL-POINTER\n"),
)

def _suite(guard: str) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as tmp:
        scripts = Path(tmp) / "scripts"
        scripts.mkdir()
        (scripts / "__init__.py").write_text("", encoding="utf-8")
        tests = ROOT / "scripts" / "smoke_vault_guard_tests.py"
        (scripts / "smoke_vault_guard_tests.py").write_bytes(tests.read_bytes())
        (scripts / "smoke_vault_guard.py").write_text(guard, encoding="utf-8")
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return subprocess.run([sys.executable, "-m", "unittest", SUITE], cwd=tmp, env=env, capture_output=True, text=True)

def _ran(proc: subprocess.CompletedProcess[str]) -> int:
    for line in proc.stderr.splitlines():
        if line.startswith("Ran "):
            return int(line.split()[1])
    return 0

def main() -> int:
    guard = (ROOT / "scripts" / "smoke_vault_guard.py").read_text(encoding="utf-8")
    base = _suite(guard)
    baseline = _ran(base)
    print(f"BASELINE rc={base.returncode} tests={baseline}")
    if base.returncode != 0 or baseline != 1:
        sys.stdout.write(base.stderr)
        return 1
    survivors = 0
    for name, old, new in MUTANTS:
        if guard.count(old) != 1:
            print(f"{name}: anchor count {guard.count(old)}"); return 1
        proc = _suite(guard.replace(old, new, 1))
        killed = proc.returncode != 0 and _ran(proc) == baseline
        print(f"MUTANT {name}: {'killed' if killed else 'SURVIVED'} rc={proc.returncode} tests={_ran(proc)}")
        survivors += not killed
    print(f"MUTANTS ran={len(MUTANTS)} baseline_tests={baseline} survivors={survivors}")
    return 1 if survivors else 0

if __name__ == "__main__":
    raise SystemExit(main())
