"""Mutant runner. Refuses to start unless an unmutated baseline printed OK and exited 0.

--no-sympy installs a sys.meta_path blocker that refuses sympy and
importlib.import_module('sym'+'py') in this process. The flag is passed
through to every per-mutant subprocess, which installs the same blocker.
"""

from __future__ import annotations

import ast
import importlib
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
GUARD = REPO / "scripts" / "smoke_vault_guard.py"
MARK = REPO / "scripts" / "mark_vault_copy.py"
TEST_ALL = REPO / "scripts" / "test_all.py"
FILES = {"guard": GUARD, "mark": MARK, "test_all": TEST_ALL}
# The first eight are the card's marked-copy mutants. The next twelve widen past the guard.
MUTANTS = (
    ("M-TEMP", "guard", ("delete", "        _refuse_temp(env, live)")),
    ("M-REALPATH", "guard", ("replace", "resolved = os.path.realpath(text)", "resolved = os.path.abspath(text)")),
    ("M-SYMLINK", "guard", ("replace", "        return os.path.islink(os.fspath(path))", "        return False")),
    ("M-STRICT", "guard", ("replace", '    return relation(child, parent, env) == "inside"', "    return True")),
    ("M-CASEFOLD", "guard", ("replace_all", ".casefold()", "")),
    ("M-EMPTY", "guard", ("delete", "    _refuse_pinned()")),
    ("M17", "guard", ("delete", "verify_pinned()  # re-check before write")),
    ("M18", "guard", ("delete", "verify_config()  # re-check before write")),
    ("M-NOFOLLOW", "guard", ("replace_all", 'getattr(os, "O_NOFOLLOW", 0)', "0")),
    ("M-REPO", "guard", ("replace", "    if _under_repo_checkout(copy_s):", "    if False and _under_repo_checkout(copy_s):")),
    ("M-SECOND", "guard", ("delete", "    _refuse_vault_shaped(copy_s, lives)")),
    ("M-TWIN", "guard", ("replace", "_folded_name(live) == folded and relation(copy, live) is None", "False")),
    ("M-DECOY", "guard", ("delete", '    paths.append(os.path.join(xdg, "SecondBrain", "security", "vault-path.txt"))')),
    ("M-LOCAL", "guard", ("delete", '        paths.append(os.path.join(local, "SecondBrain", "security", "vault-path.txt"))')),
    ("M-TEMP-MARK", "guard", ("delete", "    _refuse_temp_for_lives(env, lives)  # mark temp rule")),
    ("M-STALE", "guard", ("replace", "if age >= _MAX_AGE_S or age < -300:", "if False and (age >= _MAX_AGE_S or age < -300):")),
    ("M-OEXCL", "guard", ("replace", " | os.O_EXCL", "")),
    ("M-STAMP-NAME", "test_all", ("replace", "copy_real.name not in _SMOKE_STAMP_NAMES", "False")),
    ("M-STAMP-SUITE", "test_all", ("replace", '    if suite_id != "smoke_test":', '    if False and suite_id != "smoke_test":')),
    ("M-TEMP-OFF", "test_all", ("replace", '("TMPDIR", "TEMP", "TMP")', "()")),
    ("X-ACCOUNT", "guard", ("delete", "    paths.extend(_account_pointer_paths())  # account default, not env HOME")),
    ("X-NOFOLLOW-FINAL", "guard", ("replace", "    return getattr(os, \"O_NOFOLLOW\", 0)  # X-NOFOLLOW-FINAL", "    return 0  # X-NOFOLLOW-FINAL")),
    ("X-NOFOLLOW-DIRCOMP-OPEN", "guard", ("replace", "    return getattr(os, \"O_NOFOLLOW\", 0)  # X-NOFOLLOW-DIRCOMP-OPEN", "    return 0  # X-NOFOLLOW-DIRCOMP-OPEN")),
    ("X-NOFOLLOW-MKDIR", "guard", ("replace", "    return getattr(os, \"O_NOFOLLOW\", 0)  # X-NOFOLLOW-MKDIR", "    return 0  # X-NOFOLLOW-MKDIR")),
    ("X-NOFOLLOW-UNLINK", "guard", ("replace", "    return getattr(os, \"O_NOFOLLOW\", 0)  # X-NOFOLLOW-UNLINK", "    return 0  # X-NOFOLLOW-UNLINK")),
    ("X-WALK-ANCHOR", "guard", ("replace", "    return _open_dir_checked(anchor)  # X-WALK-ANCHOR", "    return os.open(anchor, _dir_flags())  # X-WALK-ANCHOR")),
    ("X-PTR-LINES", "guard", ("replace", "    if len(lines) != 1:", "    if False and len(lines) != 1:")),
    ("X-PTR-SYMLINK", "guard", ("replace", "    if is_symlink(path) or not os.path.isfile(path):", "    if not os.path.isfile(path):")),
    ("X-TEMP-SYMLINK", "guard", ("replace", "        if is_symlink(val) or relation(val, live, env) is not None:", "        if relation(val, live, env) is not None:")),
    ("X-TEMP-TMPONLY", "guard", ("replace", '    for key in ("TMPDIR", "TEMP", "TMP"):', '    for key in ("TMPDIR",):')),
    ("X-STAMP-PARENTS", "test_all", ("replace", "temp_real not in copy_real.parents or ", "")),
    ("X-FRESH", "guard", ("delete", "    _refuse_unless_fresh(copy_s)")),
)

# These survive because another check already refuses the same write. The
# behaviour tests still require 0 vault creates. They are not a pass of the
# removed bit by itself.
MASKED = {
    "X-NOFOLLOW-DIRCOMP-OPEN": "masked by the held-directory inode check",
    "X-NOFOLLOW-MKDIR": "masked by the held-directory inode check",
    "X-NOFOLLOW-UNLINK": "masked by the held-directory inode check",
    "X-WALK-ANCHOR": "masked by the parent inode pin taken before the open",
}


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


def expected_suite_size() -> int:
    """Count test methods in the suite source. A .pth cannot change this number."""
    tree = ast.parse((REPO / "scripts" / "smoke_vault_guard_tests.py").read_text(encoding="utf-8"))
    return sum(
        1
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    )


def _child_cmd() -> list[str]:
    # -I ignores PYTHONPATH and site. The script inserts the repo on sys.path.
    cmd = [sys.executable, "-I", str(Path(__file__).resolve()), "--run-tests"]
    if "--no-sympy" in sys.argv:
        cmd.append("--no-sympy")
    return cmd


def _child_env(marker: str) -> dict[str, str]:
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["SB_GUARD_EXEC_MARKER"] = marker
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


def _marker_count(path: Path) -> int:
    if not path.is_file():
        return 0
    try:
        return int(path.read_text(encoding="ascii").strip() or "0")
    except ValueError:
        return 0


def main() -> int:
    if "--run-tests" in sys.argv:
        return _run_tests_here()
    if "--no-sympy" in sys.argv:
        install_blocker()
        if not _blocker_holds():
            print("parent blocker did not refuse sympy", file=sys.stderr)
            return 2
    expected = expected_suite_size()
    if expected <= 2:
        print("REFUSING: suite source has no real test count", file=sys.stderr)
        return 2
    originals = {key: path.read_text(encoding="utf-8") for key, path in FILES.items()}
    with tempfile.TemporaryDirectory(prefix="sb-v6-mutant-") as tmp:
        marker = Path(tmp) / "exec-count"
        baseline = subprocess.run(
            _child_cmd(), cwd=str(REPO), env=_child_env(str(marker)), capture_output=True, text=True
        )
        ok_baseline, ok_line, ran_line = _baseline_report(baseline)
        ran_n = None
        if ran_line is not None:
            match = _RAN_LINE.match(ran_line.strip())
            ran_n = int(match.group(1)) if match is not None else None
        seen = _marker_count(marker)
        # A sitecustomize/.pth that exits 0 with 0 tests leaves the marker at 0
        # and does not match the source count. -S also keeps site from loading.
        if (
            not ok_baseline
            or ok_line is None
            or ran_line is None
            or ran_n != expected
            or seen != expected
        ):
            sys.stderr.write(baseline.stdout or "")
            sys.stderr.write(baseline.stderr or "")
            print(
                "REFUSING: baseline did not print Ran N tests, OK, and exit 0 "
                f"for the source count {expected} (ran={ran_n}, executed-marker={seen})",
                file=sys.stderr,
            )
            return 2
        print(ran_line)
        print(ok_line)
        killed = 0
        survived = 0
        executed = 0
        named: list[str] = []
        unnamed: list[str] = []
        try:
            for name, filename, spec in MUTANTS:
                target = FILES[filename]
                mutated = _apply(originals[filename], spec)
                if mutated == originals[filename]:
                    raise SystemExit(f"{name} did not change {filename}")
                target.write_text(mutated, encoding="utf-8")
                if marker.exists():
                    marker.unlink()
                proc = subprocess.run(
                    _child_cmd(), cwd=str(REPO), env=_child_env(str(marker)), capture_output=True, text=True
                )
                if _marker_count(marker) <= 0:
                    print(f"NOT-RUN {name}", file=sys.stderr)
                    continue
                executed += 1
                if proc.returncode == 0:
                    survived += 1
                    reason = MASKED.get(name)
                    if reason:
                        named.append(f"{name}: {reason}")
                        print(f"NAMED {name}", file=sys.stderr)
                    else:
                        unnamed.append(name)
                        print(f"SURVIVED {name}", file=sys.stderr)
                else:
                    killed += 1
                target.write_text(originals[filename], encoding="utf-8")
        finally:
            for key, path in FILES.items():
                path.write_text(originals[key], encoding="utf-8")
    total = len(MUTANTS)
    print(f"executed: {executed}")
    print(f"mutants: {total}")
    print(f"MUTANTS: {total} total, {killed} killed, {survived} survived")
    print("named-survivors: " + ("; ".join(named) if named else "none"))
    if executed != total or executed <= 2 or unnamed:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
