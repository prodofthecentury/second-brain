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


def invoking_line_numbers(text: str) -> list[int]:
    """Non-comment lines that invoke smoke_test. Comments are ignored."""
    hits: list[int] = []
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            continue
        if "smoke_test.py" in line or "scripts.smoke_test" in line:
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

    def test_live_vault_dir_spellings_stay_a_declared_limit(self) -> None:
        """BRAIN_VAULT_DIR realpath equal to the pointer is not this refusal."""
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
            "        print(label + ' NO_REFUSAL')\n"
        )
        payload = "\n".join(f"{label}\t{value}" for label, value in spellings)
        env = self.world.env(
            vault_dir=str(self.world.vault),
            extra={"POINTER": str(self.world.vault), "SPELLINGS": payload, "TMPDIR": str(self.world.vault)},
        )
        before = _listing(self.world.vault)
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        for label, _value in spellings:
            self.assertIn(f"{label} NO_REFUSAL", completed.stdout)
            self.assertNotIn(f"{label} REFUSED", completed.stdout)
        self.assertEqual(_listing(self.world.vault), before)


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


if __name__ == "__main__":
    unittest.main()
