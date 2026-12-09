#!/usr/bin/env python3
"""Vault-guard tests for scripts/smoke_test.py. unittest. Fake worlds only.

Scratch directories are created in the parent of TMPDIR when that parent is
writable, so a measurement that sets TMPDIR to a vault does not receive them.
They are removed in finally.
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
ALLOWLIST = REPO / "buildlog" / "loop-allowlist.txt"
_REFUSAL = "VAULT_GUARD: refused"


def smoke_script() -> Path:
    """Path of the smoke_test script. SB_SMOKE_SCRIPT overrides it for mutants."""
    override = os.environ.get("SB_SMOKE_SCRIPT", "").strip()
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[1] / "scripts" / "smoke_test.py"


def _mkdtemp(prefix: str) -> str:
    """Scratch beside TMPDIR, not inside it.

    tempfile.mkdtemp follows TMPDIR. A vault-valued TMPDIR must not receive
    these directories. When the parent of TMPDIR is not writable, use the
    default temp directory.
    """
    raw = (os.environ.get("TMPDIR") or os.environ.get("TEMP") or os.environ.get("TMP") or "").strip()
    if raw:
        try:
            current = Path(raw).expanduser().resolve()
            parent = current.parent
            if parent != current:
                probe = parent / ".sb-svg2-probe"
                probe.mkdir(exist_ok=True)
                probe.rmdir()
                return tempfile.mkdtemp(prefix=prefix, dir=str(parent))
        except OSError:
            pass
    return tempfile.mkdtemp(prefix=prefix)


_SMOKE_INVOCATION = re.compile(
    r"smoke_test\.py"
    r"|smoke_~1\.py"
    r"|scripts\.smoke_test(?![A-Za-z0-9_])"
    r"|(?<![A-Za-z0-9_])scripts[/\\]test_all\.py(?![A-Za-z0-9_])"
    r"|(?<![A-Za-z0-9_])test_all\.py(?![A-Za-z0-9_])"
    r"|scripts\.test_all(?![A-Za-z0-9_])",
    re.IGNORECASE,
)


def invoking_line_numbers(text: str) -> list[int]:
    """Non-comment lines that invoke smoke_test. Comments are ignored.

    Case variants count (SMOKE_TEST.PY, Smoke_Test.py, SMOKE_~1.PY).
    scripts/test_all.py and a bare test_all.py count because that orchestrator
    runs the smoke_test suite. A longer stem such as test_allocator.py or
    test_all_extra.py does not.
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


def _fingerprint(root: Path) -> dict[str, tuple]:
    """Content snapshot. A changed or new path counts as a write."""
    found: dict[str, tuple] = {}
    if not root.exists():
        return found
    for path in root.rglob("*"):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            found[rel] = ("link", os.readlink(path))
        elif path.is_file():
            found[rel] = ("file", path.read_bytes())
        else:
            found[rel] = ("dir",)
    return found


def _write_count(before: dict[str, tuple], after: dict[str, tuple]) -> int:
    return sum(1 for key, value in after.items() if before.get(key) != value)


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
        self.root = Path(_mkdtemp(prefix="sb-svg2-"))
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

    def test_bare_test_all_and_short_name_count_as_invocations(self) -> None:
        """Fixture lines only. The real allowlist file is not edited."""
        sample = (
            "python test_all.py\n"
            "python SMOKE_~1.PY\n"
            "# python test_all.py\n"
            "python test_all_extra.py\n"
            "python mytest_all.py\n"
            "python scripts/test_allocator.py\n"
        )
        self.assertEqual(invoking_line_numbers(sample), [1, 2])


class PlainDefaultScriptTests(_Case):
    def test_unset_exits_2_and_importtime_has_no_config_before_refusal(self) -> None:
        env = self.world.env(vault_dir=None)
        self.assertNotIn("BRAIN_VAULT_DIR", env)
        before = _listing(self.world.vault)
        completed = self._run(
            [sys.executable, "-X", "importtime", str(smoke_script())],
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
                completed = self._run([sys.executable, str(smoke_script())], env, 30)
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
                completed = self._run([sys.executable, str(smoke_script())], env, 30)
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
            [sys.executable, str(smoke_script())],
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
                completed = self._run([sys.executable, str(smoke_script())], env, 30)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertIn(_REFUSAL, completed.stderr)
                self.assertEqual(_listing(self.world.vault), before)
                self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_relative_none_and_space_tmpdir_refuse_when_cwd_is_the_vault(self) -> None:
        """TMPDIR=None and TMPDIR=<space> are relative names, not blanks to skip."""
        cases = (
            ("none-chars", "None"),
            ("null-chars", "null"),
            ("nil-chars", "nil"),
            ("nil-upper", "NIL"),
            ("one-space", " "),
            ("tab", "\t"),
            ("cf-bom", "\ufeff"),
            ("grapheme-joiner", "\u034f"),
            ("hangul-filler", "\u3164"),
        )
        for label, temp in cases:
            with self.subTest(label=label):
                env = self.world.env(vault_dir=str(self.world.copy), extra={"TMPDIR": temp})
                before = _listing(self.world.vault)
                completed = self._run(
                    [sys.executable, str(smoke_script())],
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
                completed = self._run([sys.executable, str(smoke_script())], env, 30)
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
        completed = self._run([sys.executable, str(smoke_script())], env, 30)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(_listing(self.world.vault), before)
        self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_vault_var_symlink_uses_realpath(self) -> None:
        """BRAIN_VAULT_DIR a symlink to notes is inside the pointer only after resolve.

        abspath leaves the link outside the vault, so an abspath guard would not
        refuse. TMPDIR is a scratch directory outside the vault.
        """
        link = self.world.root / "notes-link"
        link.symlink_to(self.world.notes, target_is_directory=True)
        self.assertFalse(_abspath_overlap(link, self.world.vault))
        self.assertEqual(link.resolve(), self.world.notes.resolve())
        self.assertTrue(_inside(self.world.vault, link))
        env = self.world.env(
            vault_dir=str(link),
            extra={"TMPDIR": str(self.world.scratch)},
        )
        before = _fingerprint(self.world.vault)
        completed = self._run([sys.executable, str(smoke_script())], env, 30)
        after = _fingerprint(self.world.vault)
        writes = _write_count(before, after)
        print(f"ROUTE vault-var-realpath writes={writes} rc={completed.returncode}", flush=True)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(writes, 0)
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
            [sys.executable, str(smoke_script())],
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
                before = _fingerprint(self.world.vault)
                completed = self._run([sys.executable, str(smoke_script())], env, 30)
                writes = _write_count(before, _fingerprint(self.world.vault))
                print(f"ROUTE {label} writes={writes} rc={completed.returncode}", flush=True)
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertIn(_REFUSAL, completed.stderr)
                self.assertEqual(writes, 0)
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


class _ReadBlock:
    """Make one file unreadable for the duration of the block, then restore it.

    POSIX uses mode 000. Windows holds an exclusive read handle so a second
    open fails. The same user can still delete the file after the block ends.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self._handle = None

    def __enter__(self) -> "_ReadBlock":
        if os.name == "nt":
            import ctypes

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CreateFileW.restype = ctypes.c_void_p
            kernel32.CreateFileW.argtypes = [
                ctypes.c_wchar_p,
                ctypes.c_uint32,
                ctypes.c_uint32,
                ctypes.c_void_p,
                ctypes.c_uint32,
                ctypes.c_uint32,
                ctypes.c_void_p,
            ]
            generic_read = 0x80000000
            open_existing = 3
            normal = 0x80
            handle = kernel32.CreateFileW(str(self.path), generic_read, 0, None, open_existing, normal, None)
            invalid = ctypes.c_void_p(-1).value
            if not handle or handle == invalid:
                raise OSError("CreateFileW could not lock the pointer file")
            self._handle = handle
            self._kernel32 = kernel32
        else:
            os.chmod(self.path, 0)
        try:
            self.path.read_bytes()
        except OSError:
            return self
        self.close()
        raise AssertionError("pointer file stayed readable")

    def __exit__(self, *_args: object) -> None:
        self.close()

    def close(self) -> None:
        if self._handle is not None:
            kernel32 = getattr(self, "_kernel32", None)
            if kernel32 is not None:
                import ctypes

                kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
                kernel32.CloseHandle(self._handle)
            self._handle = None
        if os.name != "nt" and self.path.exists():
            os.chmod(self.path, 0o644)


class RejectedPointerTests(_Case):
    """A pointer file that exists but is rejected refuses with zero vault writes."""

    def _refuse(self, label: str) -> None:
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.vault), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        before = _fingerprint(self.world.vault)
        completed = self._run([sys.executable, str(smoke_script())], env, 30)
        writes = _write_count(before, _fingerprint(self.world.vault))
        print(f"ROUTE rejected-{label} writes={writes} rc={completed.returncode}", flush=True)
        self.assertNotEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(writes, 0)
        self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def test_malformed_pointer_file_refuses(self) -> None:
        (self.world.security / "vault-path.txt").write_text("one\ntwo\n", encoding="utf-8")
        self._refuse("malformed")

    def test_symlink_pointer_file_refuses(self) -> None:
        target = self.world.root / "pointer-target.txt"
        target.write_text(str(self.world.vault) + "\n", encoding="utf-8")
        pointer = self.world.security / "vault-path.txt"
        pointer.unlink()
        pointer.symlink_to(target)
        self.assertTrue(pointer.is_symlink())
        self._refuse("symlink")

    def test_unreadable_pointer_file_refuses(self) -> None:
        pointer = self.world.security / "vault-path.txt"
        with _ReadBlock(pointer):
            self._refuse("unreadable")

    def test_pointer_naming_a_non_vault_refuses(self) -> None:
        not_vault = self.world.root / "not-a-vault.txt"
        not_vault.write_text("not a directory\n", encoding="utf-8")
        (self.world.security / "vault-path.txt").write_text(str(not_vault) + "\n", encoding="utf-8")
        self._refuse("non-vault")

    def test_missing_pointer_file_with_outside_temp_is_not_refused(self) -> None:
        """A missing pointer is not the exists-but-rejected case."""
        (self.world.security / "vault-path.txt").unlink()
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.scratch)},
        )
        before = _fingerprint(self.world.vault)
        proc = subprocess.Popen(
            [sys.executable, str(smoke_script())],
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
        self.assertEqual(_write_count(before, _fingerprint(self.world.vault)), 0)


class HiddenPointerRouteTests(_Case):
    def _isolated(self) -> Path:
        isolated = self.world.root / "isolated-security"
        isolated.mkdir(exist_ok=True)
        return isolated

    def _only(self, label: str, extra: dict[str, str]) -> None:
        payload = {
            "BRAIN_SECURITY_STATE_DIR": str(self._isolated()),
            "TMPDIR": str(self.world.vault),
        }
        payload.update(extra)
        env = self.world.env(vault_dir=str(self.world.copy), extra=payload)
        before = _fingerprint(self.world.vault)
        completed = self._run([sys.executable, str(smoke_script())], env, 30)
        writes = _write_count(before, _fingerprint(self.world.vault))
        print(f"ROUTE {label} writes={writes} rc={completed.returncode}", flush=True)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(writes, 0)
        self.assertFalse((self._isolated() / "embed-cache.sqlite3").exists())

    def _plant(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(str(self.world.vault) + "\n", encoding="utf-8")

    def test_userprofile_when_home_unset_refuses(self) -> None:
        """Windows USERPROFILE is the home route when HOME is unset."""
        self._plant(self.world.home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt")
        isolated = self._isolated()
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(isolated),
                "TMPDIR": str(self.world.vault),
            },
        )
        env.pop("HOME", None)
        self.assertNotIn("HOME", env)
        self.assertEqual(env["USERPROFILE"], str(self.world.home))
        before = _fingerprint(self.world.vault)
        completed = self._run([sys.executable, str(smoke_script())], env, 30)
        writes = _write_count(before, _fingerprint(self.world.vault))
        print(f"ROUTE userprofile writes={writes} rc={completed.returncode}", flush=True)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(writes, 0)

    def test_localappdata_only_pointer_refuses(self) -> None:
        local = self.world.root / "LocalAppData"
        self._plant(local / "SecondBrain" / "security" / "vault-path.txt")
        self._only("localappdata", {"LOCALAPPDATA": str(local)})

    def test_appdata_only_pointer_refuses(self) -> None:
        roaming = self.world.root / "AppDataRoaming"
        self._plant(roaming / "SecondBrain" / "security" / "vault-path.txt")
        self._only("appdata", {"APPDATA": str(roaming)})

    def test_windows_appdata_local_layout_refuses(self) -> None:
        """Windows path layout. Runs on every CI OS, including windows-latest."""
        local = self.world.root / "AppData" / "Local"
        self._plant(local / "SecondBrain" / "security" / "vault-path.txt")
        self._only("windows-appdata-local", {"LOCALAPPDATA": str(local)})

    @unittest.skipUnless(os.name == "nt", "HOME/AppData/Local fallback is Windows-only")
    def test_windows_localappdata_unset_uses_home_appdata_local(self) -> None:
        self._plant(
            self.world.home / "AppData" / "Local" / "SecondBrain" / "security" / "vault-path.txt"
        )
        self._only("windows-home-appdata-local", {})


def _mutate_411(source: str) -> str:
    old = "    temp_r = temp.expanduser().resolve()\n    pointer_r = pointer.expanduser().resolve()\n"
    new = "    temp_r = temp.expanduser().absolute()\n    pointer_r = pointer.expanduser().absolute()\n"
    if source.count(old) != 1:
        raise AssertionError("411 anchor missing")
    return source.replace(old, new, 1)


def _mutate_521(source: str) -> str:
    old = (
        "def main():\n"
        "    # Same guard as script entry. Import-then-main() lands here after the\n"
        "    # module imports; a blank or temp-overlapping run exits 2 before writes.\n"
        "    refuse_plain_default_vault_dir()\n"
        "    refuse_temp_overlap_with_pointer()\n"
    )
    new = (
        "def main():\n"
        "    # Same guard as script entry. Import-then-main() lands here after the\n"
        "    # module imports; a blank or temp-overlapping run exits 2 before writes.\n"
        "    refuse_plain_default_vault_dir()\n"
    )
    if source.count(old) != 1:
        raise AssertionError("521 anchor missing")
    return source.replace(old, new, 1)


def _mutate_localappdata(source: str) -> str:
    start = source.index("def _localappdata_pointer_file()")
    end = source.index("\ndef _appdata_pointer_file()")
    replacement = "def _localappdata_pointer_file() -> Path | None:\n    return None\n"
    return source[:start] + replacement + source[end:]


class MutantTests(unittest.TestCase):
    @unittest.skipIf(os.environ.get("SB_SKIP_MUTANTS") == "1", "mutant subprocess")
    def test_mutants_are_killed_and_counts_are_asserted(self) -> None:
        mutants = (
            ("411-abspath", _mutate_411, "test_symlink_and_dotted_tmpdir_refuse"),
            ("521-entry-only", _mutate_521, "test_import_then_main_tmpdir_on_vault_refuses"),
            ("localappdata", _mutate_localappdata, "test_localappdata_only_pointer_refuses"),
        )
        loader = unittest.TestLoader()
        baseline = loader.loadTestsFromModule(sys.modules[__name__]).countTestCases()
        defined = len(re.findall(r"^\s+def test_", Path(__file__).read_text(encoding="utf-8"), re.M))
        self.assertEqual(baseline, defined)
        self.assertGreaterEqual(baseline, 28)
        killed = 0
        overlay_root = Path(_mkdtemp(prefix="sb-svg2-mutant-"))
        try:
            for name, mutate, expected in mutants:
                overlay = overlay_root / name
                shutil.copytree(
                    REPO / "scripts",
                    overlay / "scripts",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )
                (overlay / "buildlog").mkdir()
                shutil.copy(ALLOWLIST, overlay / "buildlog" / "loop-allowlist.txt")
                script = overlay / "scripts" / "smoke_test.py"
                script.write_text(mutate(script.read_text(encoding="utf-8")), encoding="utf-8")
                env = os.environ.copy()
                env["PYTHONPATH"] = str(overlay)
                env["SB_SKIP_MUTANTS"] = "1"
                env["SB_SMOKE_SCRIPT"] = str(script)
                env["PYTHONDONTWRITEBYTECODE"] = "1"
                completed = subprocess.run(
                    [sys.executable, "-m", "unittest", "scripts.smoke_vault_guard_v2_tests"],
                    cwd=str(overlay),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=240,
                    check=False,
                )
                text = completed.stdout + "\n" + completed.stderr
                self.assertNotEqual(completed.returncode, 0, name + "\n" + text[-4000:])
                self.assertNotIn("SyntaxError", text, name)
                self.assertNotIn("IndentationError", text, name)
                self.assertRegex(text, rf"(FAIL|ERROR): .*{expected}")
                killed += 1
                print(f"MUTANT {name} killed expected={expected} rc={completed.returncode}", flush=True)
        finally:
            shutil.rmtree(overlay_root, ignore_errors=True)
        ran = len(mutants)
        self.assertEqual(ran, 3)
        self.assertEqual(killed, 3)
        line = f"MUTANTS ran={ran} killed={killed} baseline_tests={baseline}"
        print(line, flush=True)
        self.assertEqual(line, f"MUTANTS ran=3 killed=3 baseline_tests={baseline}")


if __name__ == "__main__":
    unittest.main()

