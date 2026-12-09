"""Mutation check for the BRAIN_VAULT_DIR guard in evaluate_retrieval.py and speed_benchmark.py.

Usage: python scripts/bench_vault_env_guard_mutants.py
Each mutant is applied to a temp copy of scripts/ (plus pyproject.toml and the dataset),
then scripts/bench_vault_env_guard_tests.py runs against that copy. Exit 0 only if the
unmutated copy passes and every mutant is killed (the suite fails).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ("evaluate_retrieval", "speed_benchmark")
GUARD_HEAD = 'if __name__ == "__main__":\n    import os as _sb_os\n'
GUARD_TEST = 'if not (_sb_os.environ.get("BRAIN_VAULT_DIR") or "").strip():'
MUTANTS = (
    ("no-strip", GUARD_TEST, GUARD_TEST.replace(".strip()", "")),
    ("inverted", GUARD_TEST, GUARD_TEST.replace("if not (", "if (")),
    ("exit-0", "raise SystemExit(2)", "raise SystemExit(0)"),
    ("no-exit", "raise SystemExit(2)", "pass"),
    ("name-ne", GUARD_HEAD, GUARD_HEAD.replace("==", "!=")),
    ("wrong-var", GUARD_TEST, GUARD_TEST.replace('"BRAIN_VAULT_DIR"', '"BRAIN_VAULT_DIRX"')),
    ("no-default", GUARD_TEST, GUARD_TEST.replace(' or ""', "")),
    ("path-form-only", GUARD_HEAD, GUARD_HEAD.replace(":\n", " and not __package__:\n", 1)),
    ("guard-removed", GUARD_HEAD, 'if False:\n    import os as _sb_os\n'),
    ("message-to-stdout", 'file=__import__("sys").stderr', 'file=__import__("sys").stdout'),
    ("ascii-only-strip", GUARD_TEST, GUARD_TEST.replace(".strip()", '.strip(" \\t\\n\\r\\x0b\\x0c")')),
    ("pointer-before-refuse",
     "    # Must run before scripts.config is imported: with BRAIN_VAULT_DIR blank it resolves the live vault.\n",
     "    # Must run before scripts.config is imported: with BRAIN_VAULT_DIR blank it resolves the live vault.\n"
     "    for _sb_ptr in (_sb_os.path.expanduser('~/.second_brain/vault-path.txt'),"
     "_sb_os.path.join(_sb_os.path.expanduser('~'), 'AppData', 'Roaming', 'SecondBrain', 'security', 'vault-path.txt'),"
     "_sb_os.path.join(_sb_os.path.expanduser('~'), 'AppData', 'Local', 'SecondBrain', 'security', 'vault-path.txt')):\n"
     "        try: open(_sb_ptr, encoding='utf-8').read()\n"
     "        except OSError: pass\n"),
)


def make_copy(dest: Path) -> None:
    shutil.copytree(ROOT / "scripts", dest / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(ROOT / "pyproject.toml", dest / "pyproject.toml")
    (dest / "docs").mkdir()
    shutil.copy2(ROOT / "docs" / "retrieval-evaluation-proposed.json", dest / "docs")


def suite_passes(root: Path) -> bool:
    env = dict(os.environ, SB_GUARD_TEST_ROOT=str(root))
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "-f", "-q", str(root / "scripts" / "bench_vault_env_guard_tests.py")],
        cwd=str(root), env=env, capture_output=True, text=True, timeout=1800,
    )
    return proc.returncode == 0


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="sb-guard-mutants-") as tmp:
        base = Path(tmp) / "base"
        make_copy(base)
        if not suite_passes(base):
            print("BASELINE FAILED: unmutated copy does not pass; mutants not run")
            return 1
        print("baseline: pass")
        survivors = 0
        for script in SCRIPTS:
            for name, old, new in MUTANTS:
                work = Path(tmp) / f"{script}-{name}"
                make_copy(work)
                target = work / "scripts" / f"{script}.py"
                text = target.read_text(encoding="utf-8")
                if text.count(old) != 1:
                    print(f"{script} {name}: PATTERN NOT FOUND EXACTLY ONCE")
                    return 1
                target.write_text(text.replace(old, new), encoding="utf-8")
                survived = suite_passes(work)
                survivors += survived
                print(f"{script} {name}: {'SURVIVED' if survived else 'killed'}")
                shutil.rmtree(work, ignore_errors=True)
        total = len(SCRIPTS) * len(MUTANTS)
        print(f"mutants: {total}, killed: {total - survivors}, survived: {survivors}")
        return 1 if survivors else 0


if __name__ == "__main__":
    raise SystemExit(main())
