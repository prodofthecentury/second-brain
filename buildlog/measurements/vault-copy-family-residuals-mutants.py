"""Mutant check for card H-20261209-vault-copy-family-residuals (gates G2 and G3).

Run from the repo root: uv run --frozen python buildlog/measurements/vault-copy-family-residuals-mutants.py
For each mutant, tools/measure_laptop.py is copied into a temp tree, mutated there (the
working tree is never edited), and VaultCopyRefusalFamilyTests runs against it twice:
with the #92 test file from master eee6037 ("old") and with this branch's test file ("new").
A mutant is "caught" when the tests fail. Exit 0 only if both unmutated runs pass, the new
tests catch every mutant, and the old tests miss every mutant marked old_misses.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD_SHA = "eee6037fd2b4110ef4c474265e4162fa2154782e"
TESTS = "VaultCopyRefusalFamilyTests"

REFUSE_DEF = "def refuse_vault_relations(vault: pathlib.Path, lives: list[pathlib.Path]) -> None:\n"
TOP_IMPORT = "import argparse, datetime, hashlib, json, math, os, pathlib, platform, shutil, struct\n"
REFUSE_CALL = "    refuse_vault_relations(vault, lives or [])\n"
INSIDE_MSG = '"Refusing --vault-copy inside the live vault (R2)"'
CONTAINS_MSG = '"Refusing --vault-copy that contains the live vault (R2)"'

# name -> (list of (old, new) replacements, old_misses)
MUTANTS = {
    "M1 optional sympy import inside refuse_vault_relations": (
        [(REFUSE_DEF, REFUSE_DEF + "    try:\n        import sympy  # noqa: F401\n    except ImportError:\n        pass\n")],
        True,
    ),
    "M1b unguarded sympy import inside refuse_vault_relations": (
        [(REFUSE_DEF, REFUSE_DEF + "    import sympy  # noqa: F401\n")],
        False,
    ),
    "M2 sympy import at module top": ([(TOP_IMPORT, "import sympy  # noqa: F401\n" + TOP_IMPORT)], True),
    "M3 resolve_vault_copy skips refuse_vault_relations": ([(REFUSE_CALL, "    pass\n")], True),
    "M4 inside/contains refusal messages swapped": (
        [(INSIDE_MSG, "@@INSIDE@@"), (CONTAINS_MSG, INSIDE_MSG), ("@@INSIDE@@", CONTAINS_MSG)],
        True,
    ),
}


def run(test_source: str, guard_source: str) -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        (tree / "tools").mkdir()
        (tree / "scripts").mkdir()
        (tree / "tools" / "measure_laptop.py").write_text(guard_source, encoding="utf-8")
        (tree / "scripts" / "measure_laptop_guard_tests.py").write_text(test_source, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, "scripts/measure_laptop_guard_tests.py", TESTS],
            cwd=tree, capture_output=True, text=True,
        )
        return proc.returncode == 0


def main() -> int:
    guard = (ROOT / "tools" / "measure_laptop.py").read_text(encoding="utf-8")
    new_tests = (ROOT / "scripts" / "measure_laptop_guard_tests.py").read_text(encoding="utf-8")
    old_tests = subprocess.run(
        ["git", "show", f"{OLD_SHA}:scripts/measure_laptop_guard_tests.py"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    ok = True
    old_base, new_base = run(old_tests, guard), run(new_tests, guard)
    print(f"unmutated: old={'pass' if old_base else 'FAIL'} new={'pass' if new_base else 'FAIL'}")
    ok &= old_base and new_base
    for name, (edits, old_misses) in MUTANTS.items():
        mutated = guard
        for before, after in edits:
            if before not in mutated:
                print(f"{name}: anchor not found, mutant not applied")
                return 1
            mutated = mutated.replace(before, after, 1)
        old_pass, new_pass = run(old_tests, mutated), run(new_tests, mutated)
        print(f"{name}: old={'missed' if old_pass else 'caught'} new={'missed' if new_pass else 'caught'}")
        ok &= not new_pass
        if old_misses:
            ok &= old_pass
    print("RESULT:", "all expectations met" if ok else "EXPECTATION FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    shutil.which("git") or sys.exit("git not found")
    sys.exit(main())
