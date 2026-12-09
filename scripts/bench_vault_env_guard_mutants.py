"""Mutation check for the BRAIN_VAULT_DIR guard in evaluate_retrieval.py and speed_benchmark.py.

Usage:
  python scripts/bench_vault_env_guard_mutants.py
      Exit 0 only when strace is visible and the score is exactly 24 killed, 0 survived.
  python scripts/bench_vault_env_guard_mutants.py --path-venv-bin-only
      Build a temp venv, run with PATH set to only that venv's bin, exit 0 only on 22/2
      naming both pointer-before-refuse survivors.
  python scripts/bench_vault_env_guard_mutants.py --venv-python
      Same score, but the child interpreter is that venv's python.

The runner prints executed: N. N increments only after the child suite writes an
out-of-process marker file. A perfect score with executed other than N is a non-zero
exit. The hidden score reads the summary lines and one named-survivors line. It does
not read per-mutant "SURVIVED" lines.

Declared limits:
- uv needs network when the selected Python or the locked wheels are not already local.
- A sitecustomize or .pth that writes the exec marker and then os._exit(0) still
  bypasses the count (DE-05). The count itself is not an in-process variable.
- A .pth that os._exit's before this module runs still bypasses the check (DE-05).
"""

from __future__ import annotations

import argparse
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
VISIBLE_KILLED = 24
VISIBLE_SURVIVED = 0
HIDDEN_KILLED = 22
HIDDEN_SURVIVED = 2
HIDDEN_NAMED = (
    "named-survivors: evaluate_retrieval pointer-before-refuse; "
    "speed_benchmark pointer-before-refuse"
)
UV_NEEDS_NETWORK = (
    "uv needs network when the selected Python or the locked wheels are not already local"
)
EXEC_MARKER_LIMIT = (
    "The executed count is the parent's observation of a marker file the child writes "
    "in setUpClass, not an in-process counter. A sitecustomize or .pth that writes that "
    "marker and then os._exit(0) is still a declared limit (DE-05)."
)


def mutant_total() -> int:
    return len(SCRIPTS) * len(MUTANTS)


def exit_for_score(*, executed: int, killed: int, survived: int, expect_killed: int, expect_survived: int) -> int:
    """0 only when the loop really ran every mutant and the score matches.

    A perfect killed/survived pair with executed == 0 is the "printed a score
    without looping" case and returns 1. This does not see a process that
    os._exit's before this function runs.
    """
    total = mutant_total()
    if executed != total or killed + survived != executed:
        return 1
    if killed != expect_killed or survived != expect_survived:
        return 1
    return 0


def hidden_score_ok(text: str) -> bool:
    """True only from the public summary. Per-mutant status lines are ignored."""
    lines = text.splitlines()
    parsed = _parse_counts(lines)
    if parsed is None:
        return False
    executed, killed, survived_n = parsed
    if exit_for_score(
        executed=executed,
        killed=killed,
        survived=survived_n,
        expect_killed=HIDDEN_KILLED,
        expect_survived=HIDDEN_SURVIVED,
    ) != 0:
        return False
    named = [line for line in lines if line.startswith("named-survivors: ")]
    return named == [HIDDEN_NAMED]


def _parse_counts(lines: list[str]) -> tuple[int, int, int] | None:
    executed = killed = survived = None
    for line in lines:
        if line.startswith("executed: "):
            executed = _one_int(line.removeprefix("executed: "))
        elif line.startswith("mutants: "):
            parts = [part.strip() for part in line.split(",")]
            try:
                killed = int(parts[1].removeprefix("killed: ").strip())
                survived = int(parts[2].removeprefix("survived: ").strip())
            except (IndexError, ValueError):
                return None
    if executed is None or killed is None or survived is None:
        return None
    return executed, killed, survived


def _one_int(text: str) -> int | None:
    try:
        return int(text.strip())
    except ValueError:
        return None


def make_copy(dest: Path) -> None:
    shutil.copytree(ROOT / "scripts", dest / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(ROOT / "pyproject.toml", dest / "pyproject.toml")
    (dest / "docs").mkdir()
    shutil.copy2(ROOT / "docs" / "retrieval-evaluation-proposed.json", dest / "docs")


def suite_passes(root: Path) -> tuple[bool, bool]:
    """Return (ran, passed). ran is true only when the child wrote the marker file."""
    marker = root / "sb-guard-exec-marker"
    if marker.exists():
        marker.unlink()
    env = dict(os.environ, SB_GUARD_TEST_ROOT=str(root), SB_GUARD_EXEC_MARKER=str(marker))
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "-f", "-q", str(root / "scripts" / "bench_vault_env_guard_tests.py")],
        cwd=str(root), env=env, capture_output=True, text=True, timeout=1800,
    )
    ran = marker.is_file() and marker.read_text(encoding="utf-8").strip() == "ran"
    return ran, proc.returncode == 0


def run_mutants() -> tuple[int, int, int]:
    """Run every mutant. The executed count increments only after suite_passes returns."""
    with tempfile.TemporaryDirectory(prefix="sb-guard-mutants-") as tmp:
        base = Path(tmp) / "base"
        make_copy(base)
        ran, passed = suite_passes(base)
        if not ran or not passed:
            print("BASELINE FAILED: unmutated copy does not pass; mutants not run")
            print("executed: 0")
            return 0, 0, 0
        print("baseline: pass")
        executed = 0
        survivors = 0
        survivor_names: list[str] = []
        for script in SCRIPTS:
            for name, old, new in MUTANTS:
                work = Path(tmp) / f"{script}-{name}"
                make_copy(work)
                target = work / "scripts" / f"{script}.py"
                text = target.read_text(encoding="utf-8")
                if text.count(old) != 1:
                    print(f"{script} {name}: PATTERN NOT FOUND EXACTLY ONCE")
                    print(f"executed: {executed}")
                    return executed, executed - survivors, survivors
                target.write_text(text.replace(old, new, 1), encoding="utf-8")
                child_ran, child_passed = suite_passes(work)
                if not child_ran:
                    print(f"{script} {name}: NOT-RUN")
                    shutil.rmtree(work, ignore_errors=True)
                    continue
                executed += 1
                survivors += int(child_passed)
                if child_passed:
                    survivor_names.append(f"{script} {name}")
                print(f"{script} {name}: {'SURVIVED' if child_passed else 'killed'}")
                shutil.rmtree(work, ignore_errors=True)
        killed = executed - survivors
        total = mutant_total()
        print(f"executed: {executed}")
        print(f"mutants: {total}, killed: {killed}, survived: {survivors}")
        print("named-survivors: " + ("; ".join(survivor_names) if survivor_names else "none"))
        return executed, killed, survivors


def parent_site_packages() -> str:
    found: list[str] = []
    for entry in sys.path:
        if not entry or "site-packages" not in entry.replace("\\", "/"):
            continue
        if entry not in found:
            found.append(entry)
    if not found:
        print("no site-packages on sys.path; cannot run the venv child", file=sys.stderr)
        raise SystemExit(1)
    return os.pathsep.join(found)


def venv_python(venv: Path) -> Path:
    for rel in (Path("bin") / "python", Path("Scripts") / "python.exe"):
        candidate = venv / rel
        if candidate.is_file():
            return candidate
    print("venv has no python interpreter", file=sys.stderr)
    raise SystemExit(1)


def run_hidden(*, path_lookup: bool) -> int:
    """Create a temp venv and re-run the mutant loop where strace is not on PATH."""
    print(f"declared-limit: {UV_NEEDS_NETWORK}", file=sys.stderr)
    uv = shutil.which("uv")
    if uv is None:
        print("uv is not on PATH; cannot build the strace-hidden venv", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory(prefix="sb-guard-venv-") as tmp:
        dest = Path(tmp) / "venv"
        built = subprocess.run(
            [uv, "venv", "--python", sys.executable, str(dest)],
            capture_output=True, text=True,
        )
        if built.returncode != 0:
            sys.stderr.write(built.stderr)
            print("uv venv failed", file=sys.stderr)
            return 1
        py = venv_python(dest)
        env = dict(os.environ)
        env["PATH"] = str(py.parent)
        env["PYTHONPATH"] = parent_site_packages()
        env["VIRTUAL_ENV"] = str(dest)
        env.pop("PYTHONHOME", None)
        if path_lookup:
            argv0 = "python.exe" if os.name == "nt" else "python"
        else:
            argv0 = str(py)
        proc = subprocess.run(
            [argv0, str(Path(__file__).resolve()), "--score"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=1800,
        )
    sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    if proc.returncode != 0 or not hidden_score_ok(proc.stdout):
        print(
            "wrapper: expected executed 24, killed 22, survived 2, "
            "and both pointer-before-refuse names",
            file=sys.stderr,
        )
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--path-venv-bin-only", action="store_true")
    parser.add_argument("--venv-python", action="store_true")
    args = parser.parse_args(argv)
    if args.path_venv_bin_only and args.venv_python:
        print("pass only one of --path-venv-bin-only and --venv-python", file=sys.stderr)
        return 2
    if args.path_venv_bin_only or args.venv_python:
        return run_hidden(path_lookup=args.path_venv_bin_only)
    executed, killed, survived = run_mutants()
    if args.score:
        return 0 if executed == mutant_total() and killed + survived == executed else 1
    return exit_for_score(
        executed=executed,
        killed=killed,
        survived=survived,
        expect_killed=VISIBLE_KILLED,
        expect_survived=VISIBLE_SURVIVED,
    )


if __name__ == "__main__":
    raise SystemExit(main())
