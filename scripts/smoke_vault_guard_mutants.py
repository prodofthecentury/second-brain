"""Mutant runner. Refuses to start unless an unmutated baseline printed OK and exited 0.

--no-sympy installs a sys.meta_path blocker that refuses sympy and
importlib.import_module('sym'+'py') in this process. The flag is passed
through to every per-mutant subprocess, which installs the same blocker.
"""

from __future__ import annotations

import importlib
import os
import re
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


_RAN_LINE = re.compile(r"^Ran (\d+) tests?\b")


def _baseline_report(proc: subprocess.CompletedProcess[str]) -> tuple[bool, str | None, str | None]:
    """Require exit 0, a line OK, and a Ran N tests line with N greater than 0."""
    if proc.returncode != 0:
        return False, None, None
    blob = (proc.stdout or "") + "\n" + (proc.stderr or "")
    ok_line = None
    ran_line = None
    ran_n = None
    for line in blob.splitlines():
        stripped = line.strip()
        if stripped == "OK" and ok_line is None:
            ok_line = stripped
        match = _RAN_LINE.match(stripped)
        if match is not None and ran_line is None:
            ran_line = stripped
            ran_n = int(match.group(1))
    good = ok_line is not None and ran_n is not None and ran_n > 0
    return good, ok_line, ran_line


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
    ok_baseline, ok_line, ran_line = _baseline_report(baseline)
    if not ok_baseline or ok_line is None or ran_line is None:
        sys.stderr.write(baseline.stdout or "")
        sys.stderr.write(baseline.stderr or "")
        print("REFUSING: baseline did not print Ran N tests, OK, and exit 0", file=sys.stderr)
        return 2
    print(ran_line)
    print(ok_line)
    original = GUARD.read_text(encoding="utf-8")
    killed = 0
    survived = 0
    executed = 0
    try:
        for name, spec in MUTANTS:
            mutated = _apply(original, spec)
            if mutated == original:
                raise SystemExit(f"{name} did not change the guard")
            GUARD.write_text(mutated, encoding="utf-8")
            proc = subprocess.run(_child_cmd(), cwd=str(REPO), env=_child_env(), capture_output=True, text=True)
            executed += 1
            if proc.returncode == 0:
                survived += 1
                print(f"SURVIVED {name}", file=sys.stderr)
            else:
                killed += 1
    finally:
        GUARD.write_text(original, encoding="utf-8")
    total = len(MUTANTS)
    print(f"MUTANTS: {total} total, {killed} killed, {survived} survived")
    if executed != total or executed <= 2 or killed != total or survived != 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
