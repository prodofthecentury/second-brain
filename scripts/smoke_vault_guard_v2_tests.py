#!/usr/bin/env python3
"""Vault-guard tests for scripts/smoke_test.py. unittest. Fake worlds only.

Temp directories come from tempfile.mkdtemp and are removed in finally.
The test process does not import scripts.config. Child processes get a
fresh environment whose HOME, XDG_STATE_HOME and BRAIN_SECURITY_STATE_DIR
sit inside that temp directory. A resolved pointer outside that directory
refuses the case before any smoke_test run.
"""

from __future__ import annotations

import builtins
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "smoke_test.py"
ALLOWLIST = REPO / "buildlog" / "loop-allowlist.txt"
_REFUSAL = "VAULT_GUARD: refused"


_SMOKE_INVOCATION = re.compile(
    r"smoke_test\.py"
    r"|scripts\.smoke_test(?![A-Za-z0-9_])"
    r"|(?<![A-Za-z0-9_])scripts[/\\]test_all\.py(?![A-Za-z0-9_])"
    r"|scripts\.test_all(?![A-Za-z0-9_])",
    re.IGNORECASE,
)


def invoking_line_numbers(text: str) -> list[int]:
    """Non-comment lines that invoke smoke_test. Comments are ignored.

    Case variants count (SMOKE_TEST.PY, Smoke_Test.py). scripts/test_all.py
    counts because that orchestrator runs the smoke_test suite. A longer stem
    such as test_allocator.py does not.
    """
    hits: list[int] = []
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            continue
        if _SMOKE_INVOCATION.search(line):
            hits.append(number)
    return hits


def _listing(root: Path) -> list[str]:
    if not root.exists():
        return []
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*"))


def _inside(root: Path, path: Path) -> bool:
    resolved = path.resolve()
    base = root.resolve()
    return resolved == base or base in resolved.parents


def _abspath_overlap(temp: Path, pointer: Path) -> bool:
    """Lexical overlap. abspath does not follow symlinks and must not be used as the guard."""
    temp_a = Path(os.path.abspath(os.path.expanduser(str(temp))))
    pointer_a = Path(os.path.abspath(os.path.expanduser(str(pointer))))
    if temp_a == pointer_a:
        return True
    try:
        temp_a.relative_to(pointer_a)
        return True
    except ValueError:
        pass
    try:
        pointer_a.relative_to(temp_a)
        return True
    except ValueError:
        return False


class _World:
    def __init__(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="sb-svg2-"))
        self.home = self.root / "home"
        self.xdg = self.root / "xdg"
        self.security = self.root / "security"
        self.parent = self.root / "parent"
        self.vault = self.parent / "vault"
        self.notes = self.vault / "notes"
        self.copy = self.root / "copy"
        self.scratch = self.root / "scratch"
        for path in (self.home, self.xdg, self.security, self.notes, self.copy, self.scratch):
            path.mkdir(parents=True, exist_ok=True)
        (self.vault / "marker.txt").write_text("marker\n", encoding="utf-8")
        (self.notes / "n.txt").write_text("note\n", encoding="utf-8")
        (self.security / "vault-path.txt").write_text(str(self.vault) + "\n", encoding="utf-8")
        for label, path in (
            ("vault", self.vault),
            ("security", self.security),
            ("home", self.home),
            ("copy", self.copy),
        ):
            if not _inside(self.root, path):
                self.close()
                raise RuntimeError(f"refuse: {label} resolved outside the fake world")

    def close(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def env(self, *, vault_dir: str | None, extra: dict[str, str] | None = None) -> dict[str, str]:
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(self.home),
            "USERPROFILE": str(self.home),
            "XDG_STATE_HOME": str(self.xdg),
            "BRAIN_SECURITY_STATE_DIR": str(self.security),
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONPATH": str(REPO),
        }
        for key in ("SYSTEMROOT", "COMSPEC", "PATHEXT", "WINDIR"):
            if key in os.environ:
                env[key] = os.environ[key]
        if vault_dir is not None:
            env["BRAIN_VAULT_DIR"] = vault_dir
        if extra:
            env.update(extra)
        return env


class _Case(unittest.TestCase):
    def setUp(self) -> None:
        self.world = _World()
        self.addCleanup(self.world.close)

    def _run(
        self,
        argv: list[str],
        env: dict[str, str],
        timeout: float,
        cwd: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            argv,
            cwd=str(REPO if cwd is None else cwd),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

class AllowlistInvocationTests(unittest.TestCase):
    def test_detector_fires_on_pre_removal_command(self) -> None:
        sample = (
            "test-vault-copy: only this script\n"
            "    python scripts/smoke_test.py\n"
            "# python scripts/smoke_test.py stays a comment\n"
            "  one line: $env:PATH = x; python scripts/smoke_test.py\n"
        )
        self.assertEqual(invoking_line_numbers(sample), [2, 4])

    def test_current_allowlist_has_no_smoke_invocation(self) -> None:
        text = ALLOWLIST.read_text(encoding="utf-8")
        self.assertEqual(invoking_line_numbers(text), [])

    def test_case_variants_and_test_all_count_as_invocations(self) -> None:
        """Fixture lines only. The real allowlist file is not edited."""
        sample = (
            "    python scripts/SMOKE_TEST.PY\n"
            "scripts/Smoke_Test.py\n"
            "python scripts/test_all.py\n"
            "# python scripts/SMOKE_TEST.PY\n"
            "python scripts/test_allocator.py\n"
            "python scripts/test_all_extra.py\n"
        )
        self.assertEqual(invoking_line_numbers(sample), [1, 2, 3])


class PlainDefaultScriptTests(_Case):
    def test_unset_exits_2_and_importtime_has_no_config_before_refusal(self) -> None:
        env = self.world.env(vault_dir=None)
        self.assertNotIn("BRAIN_VAULT_DIR", env)
        before = _listing(self.world.vault)
        completed = self._run(
            [sys.executable, "-X", "importtime", str(SCRIPT)],
            env,
            30,
        )
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        before_refusal = completed.stderr.split(_REFUSAL, 1)[0]
        self.assertNotIn("scripts.config", before_refusal)
        self.assertNotIn("scripts/config.py", before_refusal)
        self.assertEqual(_listing(self.world.vault), before)
        self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_unicode_and_literal_none_exit_2(self) -> None:
        values = (
            "",
            " \t",
            "\u00a0",
            "\u2007",
            "\u3000",
            "\ufeff",
            "\u200b",
            "None",
            "\ufeffNone",
            " \u00a0None\u200b ",
        )
        for value in values:
            with self.subTest(value=ascii(value)):
                env = self.world.env(vault_dir=value)
                before = _listing(self.world.vault)
                completed = self._run([sys.executable, str(SCRIPT)], env, 30)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertIn(_REFUSAL, completed.stderr)
                self.assertEqual(_listing(self.world.vault), before)
                self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_none_null_and_grapheme_joiner_exit_2(self) -> None:
        values = (
            "none",
            "NONE",
            "null",
            "NULL",
            "\u034f",
            "\u034fNone",
            "n\u034fone",
            "N\u034fU\u034fL\u034fL",
        )
        for value in values:
            with self.subTest(value=ascii(value)):
                env = self.world.env(vault_dir=value)
                before = _listing(self.world.vault)
                completed = self._run([sys.executable, str(SCRIPT)], env, 30)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertIn(_REFUSAL, completed.stderr)
                self.assertEqual(_listing(self.world.vault), before)
                self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_disposable_copy_is_not_refused_for_blank_or_scratch_temp(self) -> None:
        """Must-not-fire: a scratch temp outside the pointer vault, copy set."""
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.scratch)},
        )
        before = _listing(self.world.vault)
        proc = subprocess.Popen(
            [sys.executable, str(SCRIPT)],
            cwd=str(REPO),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            try:
                _out, err = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                _out, err = proc.communicate()
            err = err or ""
            self.assertNotIn(_REFUSAL, err)
            self.assertNotEqual(proc.returncode, 2)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
        self.assertEqual(_listing(self.world.vault), before)


class TempOverlapScriptTests(_Case):
    def test_tmpdir_temp_and_tmp_overlap_refuse(self) -> None:
        cases = (
            ("TMPDIR", str(self.world.vault)),
            ("TEMP", str(self.world.notes)),
            ("TMP", str(self.world.parent)),
        )
        for key, temp in cases:
            with self.subTest(key=key):
                env = self.world.env(vault_dir=str(self.world.copy), extra={key: temp})
                before = _listing(self.world.vault)
                completed = self._run([sys.executable, str(SCRIPT)], env, 30)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertIn(_REFUSAL, completed.stderr)
                self.assertEqual(_listing(self.world.vault), before)
                self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_relative_none_and_space_tmpdir_refuse_when_cwd_is_the_vault(self) -> None:
        """TMPDIR=None and TMPDIR=<space> are relative names, not blanks to skip."""
        cases = (
            ("none-chars", "None"),
            ("one-space", " "),
            ("tab", "\t"),
            ("cf-bom", "\ufeff"),
        )
        for label, temp in cases:
            with self.subTest(label=label):
                env = self.world.env(vault_dir=str(self.world.copy), extra={"TMPDIR": temp})
                before = _listing(self.world.vault)
                completed = self._run(
                    [sys.executable, str(SCRIPT)],
                    env,
                    30,
                    cwd=self.world.vault,
                )
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertIn(_REFUSAL, completed.stderr)
                self.assertEqual(_listing(self.world.vault), before)
                self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_symlink_and_dotted_tmpdir_refuse(self) -> None:
        """A temp symlink to the vault is invisible to abspath and still refused."""
        link = self.world.root / "temp-link"
        link.symlink_to(self.world.vault, target_is_directory=True)
        self.assertFalse(_abspath_overlap(link, self.world.vault))
        self.assertEqual(link.resolve(), self.world.vault.resolve())
        dotted = self.world.scratch / ".." / self.world.parent.name / self.world.vault.name
        dotted_text = dotted.as_posix()
        self.assertIn("..", dotted_text)
        cases = (
            ("symlink", str(link)),
            ("dotted", dotted_text),
        )
        for label, temp in cases:
            with self.subTest(label=label):
                env = self.world.env(vault_dir=str(self.world.copy), extra={"TMPDIR": temp})
                before = _listing(self.world.vault)
                completed = self._run([sys.executable, str(SCRIPT)], env, 30)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertIn(_REFUSAL, completed.stderr)
                self.assertEqual(_listing(self.world.vault), before)
                self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_live_vault_plus_tmpdir_records_declared_limit(self) -> None:
        """Declared limit: BRAIN_VAULT_DIR realpath equal to the pointer, TMPDIR on that vault.

        The card leaves this combined hole open. A future change may refuse it.
        This test records either outcome and does not require the hole to stay
        open, does not require exit 0, and does not count writes.
        """
        spellings = [
            ("exact", str(self.world.vault)),
            ("trailing-sep", str(self.world.vault) + os.sep),
            ("dotted", str(self.world.vault / ".." / self.world.vault.name)),
        ]
        link = self.world.root / "vault-link"
        try:
            link.symlink_to(self.world.vault, target_is_directory=True)
        except OSError:
            link = None
        else:
            spellings.append(("symlink", str(link)))
        code = (
            "import os\n"
            "import scripts.smoke_test as smoke\n"
            "for line in os.environ['SPELLINGS'].splitlines():\n"
            "    label, value = line.split('\\t', 1)\n"
            "    os.environ['BRAIN_VAULT_DIR'] = value\n"
            "    os.environ['TMPDIR'] = os.environ['POINTER']\n"
            "    try:\n"
            "        smoke.refuse_temp_overlap_with_pointer()\n"
            "    except SystemExit:\n"
            "        print(label + ' REFUSED')\n"
            "    else:\n"
            "        print(label + ' DECLARED_LIMIT_OPEN')\n"
        )
        payload = "\n".join(f"{label}\t{value}" for label, value in spellings)
        env = self.world.env(
            vault_dir=str(self.world.vault),
            extra={"POINTER": str(self.world.vault), "SPELLINGS": payload, "TMPDIR": str(self.world.vault)},
        )
        before = _listing(self.world.vault)
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertNotIn("Traceback", completed.stderr)
        for label, _value in spellings:
            refused = f"{label} REFUSED" in completed.stdout
            opened = f"{label} DECLARED_LIMIT_OPEN" in completed.stdout
            self.assertTrue(refused ^ opened, completed.stdout + completed.stderr)
        self.assertEqual(_listing(self.world.vault), before)

    def test_notes_inside_pointer_refuses_even_with_outside_temp(self) -> None:
        env = self.world.env(
            vault_dir=str(self.world.notes),
            extra={"TMPDIR": str(self.world.scratch)},
        )
        before = _listing(self.world.vault)
        completed = self._run([sys.executable, str(SCRIPT)], env, 30)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(_listing(self.world.vault), before)
        self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_notes_outside_the_pointer_is_not_refused_for_the_name(self) -> None:
        """Must-not-fire: a notes directory that is not inside the pointer vault."""
        outside = self.world.copy / "notes"
        outside.mkdir()
        env = self.world.env(
            vault_dir=str(outside),
            extra={"TMPDIR": str(self.world.scratch)},
        )
        before = _listing(self.world.vault)
        proc = subprocess.Popen(
            [sys.executable, str(SCRIPT)],
            cwd=str(REPO),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            try:
                _out, err = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                _out, err = proc.communicate()
            err = err or ""
            self.assertNotIn(_REFUSAL, err)
            self.assertNotEqual(proc.returncode, 2)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
        self.assertEqual(_listing(self.world.vault), before)

    def test_redirected_security_dir_still_sees_xdg_or_home_pointer(self) -> None:
        isolated = self.world.root / "isolated-security"
        isolated.mkdir()
        xdg_file = self.world.xdg / "SecondBrain" / "security" / "vault-path.txt"
        home_file = self.world.home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt"
        for label, pointer_file in (("xdg", xdg_file), ("home", home_file)):
            with self.subTest(label=label):
                if xdg_file.exists():
                    xdg_file.unlink()
                if home_file.exists():
                    home_file.unlink()
                pointer_file.parent.mkdir(parents=True, exist_ok=True)
                pointer_file.write_text(str(self.world.vault) + "\n", encoding="utf-8")
                env = self.world.env(
                    vault_dir=str(self.world.copy),
                    extra={
                        "BRAIN_SECURITY_STATE_DIR": str(isolated),
                        "TMPDIR": str(self.world.vault),
                    },
                )
                before = _listing(self.world.vault)
                completed = self._run([sys.executable, str(SCRIPT)], env, 30)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertIn(_REFUSAL, completed.stderr)
                self.assertEqual(_listing(self.world.vault), before)
                self.assertFalse((isolated / "embed-cache.sqlite3").exists())


class ImportThenMainTests(_Case):
    def test_import_then_main_unset_exits_2_without_new_vault_entries(self) -> None:
        code = "import scripts.smoke_test as smoke\nsmoke.main()\n"
        env = self.world.env(vault_dir=None)
        before = _listing(self.world.vault)
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(_listing(self.world.vault), before)
        self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_import_then_main_tmpdir_on_vault_refuses(self) -> None:
        """Temp check inside main(), not only under script entry."""
        code = "import scripts.smoke_test as smoke\nsmoke.main()\n"
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.vault)},
        )
        before = _listing(self.world.vault)
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(_listing(self.world.vault), before)
        self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())


class TempRelationFamilyTests(_Case):
    def test_generated_family_both_sympy_modes(self) -> None:
        code = r"""
import builtins
import os
import random
import sys
from pathlib import Path

import scripts.smoke_test as smoke

root = Path(os.environ["FAMILY_ROOT"])
rng = random.Random(20261209)
pairs = []
for index in range(3):
    token = f"t{rng.randrange(10**6):06d}"
    pointer = root / f"ptr-{token}"
    notes = pointer / "notes"
    parent = root / f"parent-{token}"
    nested = parent / "vault"
    scratch = root / f"scratch-{token}"
    prefix = root / (f"ptr-{token}-nbr")
    unrelated = root / f"other-{token}" / "copy"
    for path in (notes, nested, scratch, prefix, unrelated):
        path.mkdir(parents=True, exist_ok=True)
    pairs.extend((
        (scratch, pointer, False),
        (prefix, pointer, False),
        (unrelated, pointer, False),
        (pointer, pointer, True),
        (notes, pointer, True),
        (parent, nested, True),
    ))

def run():
    return [smoke.temp_path_overlaps_pointer(temp, pointer) == expect for temp, pointer, expect in pairs]

natural = run()
real_import = builtins.__import__

def blocked(name, *args, **kwargs):
    if name == "sympy" or name.startswith("sympy."):
        raise ImportError("sympy blocked")
    return real_import(name, *args, **kwargs)

builtins.__import__ = blocked
try:
    blocked_results = run()
finally:
    builtins.__import__ = real_import
if natural != blocked_results or not all(natural):
    print("FAMILY_MISMATCH", natural, blocked_results)
    sys.exit(1)
must_fire = sum(1 for _t, _p, expect in pairs if expect)
must_not = sum(1 for _t, _p, expect in pairs if not expect)
print(f"FAMILY ok must_fire={must_fire} must_not_fire={must_not} modes=2")
"""
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"FAMILY_ROOT": str(self.world.root / "family"), "TMPDIR": str(self.world.scratch)},
        )
        (self.world.root / "family").mkdir()
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        self.assertIn("FAMILY ok must_fire=9 must_not_fire=9 modes=2", completed.stdout)

    def test_sentinel_family_both_sympy_modes(self) -> None:
        code = r"""
import builtins
import os
import random
import sys

import scripts.smoke_test as smoke

rng = random.Random(20261209)
ignorable = "\u034f"
wrappers = ("", " ", "\ufeff", ignorable, " \u00a0")

def vary_case(text: str) -> str:
    chars = []
    for ch in text:
        chars.append(ch.upper() if rng.randrange(2) else ch)
    return "".join(chars)

fire = []
for base in ("none", "null"):
    for _ in range(4):
        token = vary_case(base)
        fire.append(rng.choice(wrappers) + token + rng.choice(wrappers))
    fire.append(ignorable.join(base))
calm = [
    "note",
    "non",
    "nonevent",
    "nullable",
    "nil",
    "notebook",
    "nullary",
    "notes",
    "NoneSuch",
    os.environ["COPY_DIR"],
]

def run():
    fired = [smoke.brain_vault_dir_refused(value) for value in fire]
    quiet = [not smoke.brain_vault_dir_refused(value) for value in calm]
    return fired, quiet

natural_fire, natural_calm = run()
real_import = builtins.__import__

def blocked(name, *args, **kwargs):
    if name == "sympy" or name.startswith("sympy."):
        raise ImportError("sympy blocked")
    return real_import(name, *args, **kwargs)

builtins.__import__ = blocked
try:
    blocked_fire, blocked_calm = run()
finally:
    builtins.__import__ = real_import
if natural_fire != blocked_fire or natural_calm != blocked_calm or not all(natural_fire) or not all(natural_calm):
    print("SENTINEL_MISMATCH", natural_fire, natural_calm, blocked_fire, blocked_calm)
    sys.exit(1)
print(f"SENTINEL ok must_fire={len(fire)} must_not_fire={len(calm)} modes=2")
"""
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"COPY_DIR": str(self.world.copy), "TMPDIR": str(self.world.scratch)},
        )
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        self.assertIn("SENTINEL ok must_fire=10 must_not_fire=10 modes=2", completed.stdout)


if __name__ == "__main__":
    unittest.main()
