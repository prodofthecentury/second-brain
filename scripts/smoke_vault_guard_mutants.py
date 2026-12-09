"""Mutant runner. Refuses to start unless an unmutated baseline printed OK and exited 0.

--no-sympy installs a sys.meta_path blocker that refuses sympy and
importlib.import_module('sym'+'py') in this process. The flag is passed
through to every per-mutant subprocess, which installs the same blocker.
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GUARD = REPO / "scripts" / "smoke_vault_guard.py"
MUTANTS = (
    ("M-TEMP", ("delete", "        _refuse_temp(env, live)")),
    ("M-REALPATH", ("replace", "resolved = os.path.realpath(text)", "resolved = os.path.abspath(text)")),
    ("M-SYMLINK", ("replace", "        return os.path.islink(os.fspath(path))", "        return False")),
    ("M-STRICT", ("replace", '    return relation(child, parent, env) == "inside"', "    return True")),
    ("M-CASEFOLD", ("replace_all", ".casefold()", "")),
    ("M-EMPTY", ("delete", "    _refuse_pinned()")),
    ("M17", ("delete", "verify_pinned()  # re-check before write")),
    ("M18", ("delete", "verify_config()  # re-check before write")),
)


class _SympyBlocker:
    def find_spec(self, fullname, path, target=None):  # noqa: ANN001
        if fullname == "sympy" or fullname.startswith("sympy."):
            raise ImportError("refusing sympy")
        return None


def install_blocker() -> None:
    sys.meta_path.insert(0, _SympyBlocker())
    original = importlib.import_module

    def wrapped(name, package=None):  # noqa: ANN001
        if name == "sym" + "py" or (isinstance(name, str) and name.startswith("sym" + "py" + ".")):
            raise ImportError("refusing sympy")
        return original(name, package)

    importlib.import_module = wrapped


def _blocker_holds() -> bool:
    try:
        importlib.import_module("sym" + "py")
    except ImportError as exc:
        return "refusing sympy" in str(exc)
    return False


def _run_tests_here() -> int:
    if "--no-sympy" in sys.argv:
        install_blocker()
        if not _blocker_holds():
            print("blocker did not refuse sympy", file=sys.stderr)
            return 2
    import unittest

    program = unittest.TestProgram(
        module=None,
        argv=["unittest", "scripts.smoke_vault_guard_tests", "-v"],
        exit=False,
    )
    return 0 if program.result.wasSuccessful() else 1


def _child_cmd() -> list[str]:
    cmd = [sys.executable, str(Path(__file__).resolve()), "--run-tests"]
    if "--no-sympy" in sys.argv:
        cmd.append("--no-sympy")
    return cmd


def _child_env() -> dict[str, str]:
    env = os.environ.copy()
    previous = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(REPO) if not previous else str(REPO) + os.pathsep + previous
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _baseline_ok(proc: subprocess.CompletedProcess[str]) -> bool:
    if proc.returncode != 0:
        return False
    blob = (proc.stdout or "") + "\n" + (proc.stderr or "")
    return any(line.strip() == "OK" for line in blob.splitlines())


def _delete_line(text: str, needle: str) -> str:
    lines = text.splitlines(keepends=True)
    hits = [index for index, line in enumerate(lines) if needle in line]
    if len(hits) != 1:
        raise SystemExit(f"needle count for {needle!r} is {len(hits)}")
    del lines[hits[0]]
    return "".join(lines)


def _replace(text: str, old: str, new: str, *, all_hits: bool) -> str:
    count = text.count(old)
    if all_hits:
        if count < 1:
            raise SystemExit(f"replace count for {old!r} is {count}")
        return text.replace(old, new)
    if count != 1:
        raise SystemExit(f"replace count for {old!r} is {count}")
    return text.replace(old, new, 1)


def _apply(text: str, spec: tuple) -> str:
    kind = spec[0]
    if kind == "delete":
        return _delete_line(text, spec[1])
    if kind == "replace":
        return _replace(text, spec[1], spec[2], all_hits=False)
    if kind == "replace_all":
        return _replace(text, spec[1], spec[2], all_hits=True)
    raise SystemExit(f"unknown mutant op {kind}")


def main() -> int:
    if "--run-tests" in sys.argv:
        return _run_tests_here()
    if "--no-sympy" in sys.argv:
        install_blocker()
        if not _blocker_holds():
            print("parent blocker did not refuse sympy", file=sys.stderr)
            return 2
    baseline = subprocess.run(_child_cmd(), cwd=str(REPO), env=_child_env(), capture_output=True, text=True)
    if not _baseline_ok(baseline):
        sys.stderr.write(baseline.stdout or "")
        sys.stderr.write(baseline.stderr or "")
        print("REFUSING: baseline did not print OK and exit 0", file=sys.stderr)
        return 2
    baseline_blob = (baseline.stdout or "") + "\n" + (baseline.stderr or "")
    for line in baseline_blob.splitlines():
        if line.strip() == "OK":
            print(line.strip())
            break
    original = GUARD.read_text(encoding="utf-8")
    killed = 0
    survived = 0
    try:
        for name, spec in MUTANTS:
            mutated = _apply(original, spec)
            if mutated == original:
                raise SystemExit(f"{name} did not change the guard")
            GUARD.write_text(mutated, encoding="utf-8")
            proc = subprocess.run(_child_cmd(), cwd=str(REPO), env=_child_env(), capture_output=True, text=True)
            if proc.returncode == 0:
                survived += 1
                print(f"SURVIVED {name}", file=sys.stderr)
            else:
                killed += 1
    finally:
        GUARD.write_text(original, encoding="utf-8")
    total = len(MUTANTS)
    print(f"MUTANTS: {total} total, {killed} killed, {survived} survived")
    return 0 if killed == total and survived == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
