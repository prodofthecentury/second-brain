#!/usr/bin/env python3
"""Vault-guard tests for scripts/smoke_vault_guard_v3.py. unittest. Fake worlds only.

Scratch is created outside any BRAIN_VAULT_DIR vault, including when TMPDIR is
<vault>/notes. It is removed in finally. The test process does not import
scripts.config. Child processes get a fresh environment whose HOME,
XDG_STATE_HOME, LOCALAPPDATA, APPDATA, USERPROFILE, TMPDIR, TEMP, TMP, and
BRAIN_SECURITY_STATE_DIR sit inside that temp directory.
"""

from __future__ import annotations

import hashlib
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

import scripts.smoke_vault_guard_v3 as guard


REPO = Path(__file__).resolve().parents[1]
_REFUSAL = "VAULT_GUARD: refused"
# Filled with the measured count after the suite is counted. The mutant
# baseline must equal this number, not ">0".
EXPECTED_BASELINE_TESTS = 63


def smoke_script() -> Path:
    """Path of the smoke_test script. SB_SMOKE_SCRIPT overrides it for mutants."""
    override = os.environ.get("SB_SMOKE_SCRIPT", "").strip()
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[1] / "scripts" / "smoke_test.py"


def _mkdtemp(prefix: str) -> str:
    return guard.make_scratch_dir(prefix)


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


def tree_listing(root: Path) -> bytes:
    """Every path under root, with type, size, and content hash. Byte-comparable."""
    lines: list[str] = []
    if not root.exists() and not root.is_symlink():
        return b""
    paths = [root]
    if root.exists() and not root.is_symlink():
        paths.extend(sorted(root.rglob("*"), key=lambda item: item.relative_to(root).as_posix()))
    for path in paths:
        rel = "." if path == root else path.relative_to(root).as_posix()
        if path.is_symlink():
            kind = "symlink"
            payload = hashlib.sha256(os.readlink(path).encode("utf-8", "surrogateescape")).hexdigest()
            size = "0"
        elif path.is_file():
            data = path.read_bytes()
            kind = "file"
            payload = hashlib.sha256(data).hexdigest()
            size = str(len(data))
        elif path.is_dir():
            kind = "dir"
            payload = "-"
            size = "0"
        else:
            kind = "other"
            payload = "-"
            size = "0"
        lines.append(f"{rel}\t{kind}\t{size}\t{payload}")
    return ("\n".join(lines) + "\n").encode("utf-8")


def _fingerprint(root: Path) -> dict[str, tuple]:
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


def _write_names(before: dict[str, tuple], after: dict[str, tuple]) -> list[str]:
    return sorted(key for key, value in after.items() if before.get(key) != value)


def _inside(root: Path, path: Path) -> bool:
    return guard.realpath_inside(path, root)


def _abspath_overlap(temp: Path, pointer: Path) -> bool:
    """Lexical overlap. abspath does not follow symlinks and must not be the guard."""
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
        self.root = Path(_mkdtemp(prefix="sb-svg3-"))
        self.home = self.root / "home"
        self.xdg = self.root / "xdg"
        self.security = self.root / "security"
        self.parent = self.root / "parent"
        self.vault = self.parent / "vault"
        self.notes = self.vault / "notes"
        self.copy = self.root / "copy"
        self.scratch = self.root / "scratch"
        self.localapp = self.root / "LocalAppDataEmpty"
        self.appdata = self.root / "AppDataRoamingEmpty"
        self.data_home = self.root / "xdg-data"
        self.config_home = self.root / "xdg-config"
        for path in (
            self.home,
            self.xdg,
            self.security,
            self.notes,
            self.copy,
            self.scratch,
            self.localapp,
            self.appdata,
            self.data_home,
            self.config_home,
        ):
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
            "XDG_DATA_HOME": str(self.data_home),
            "XDG_CONFIG_HOME": str(self.config_home),
            "XDG_CACHE_HOME": str(self.root / "xdg-cache"),
            "LOCALAPPDATA": str(self.localapp),
            "APPDATA": str(self.appdata),
            "BRAIN_SECURITY_STATE_DIR": str(self.security),
            "TMPDIR": str(self.scratch),
            "TEMP": str(self.scratch),
            "TMP": str(self.scratch),
            "LANG": "C.UTF-8",
            "LC_ALL": "C.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONPATH": str(REPO),
        }
        (self.root / "xdg-cache").mkdir(exist_ok=True)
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

    def _refuse_route(
        self,
        label: str,
        env: dict[str, str],
        cwd: Path | None = None,
        roots: list[Path] | None = None,
    ) -> None:
        watched = roots if roots is not None else [self.world.vault]
        before = [tree_listing(root) for root in watched]
        completed = self._run([sys.executable, str(smoke_script())], env, 30, cwd=cwd)
        after = [tree_listing(root) for root in watched]
        same = before == after
        print(
            f"ROUTE {label} writes={0 if same else 1} rc={completed.returncode} listing_identical={same}",
            flush=True,
        )
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        for root, snap, now in zip(watched, before, after):
            self.assertEqual(snap, now, str(root))
        self.assertFalse((self.world.security / "embed-cache.sqlite3").exists())

    def _allow_route(self, label: str, env: dict[str, str], roots: list[Path] | None = None) -> None:
        """A must-not-fire route: not exit 2, and the watched trees stay byte-identical."""
        watched = roots if roots is not None else [self.world.vault]
        before = [tree_listing(root) for root in watched]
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
                _out, err = proc.communicate(timeout=20)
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
        for root, snap in zip(watched, before):
            self.assertEqual(tree_listing(root), snap, str(root))
        print(f"ROUTE {label} writes=0 rc={proc.returncode} listing_identical=True", flush=True)


class AllowlistInvocationTests(unittest.TestCase):
    def test_detector_fires_on_pre_removal_command(self) -> None:
        sample = (
            "test-vault-copy: only this script\n"
            "    python scripts/smoke_test.py\n"
            "# python scripts/smoke_test.py stays a comment\n"
            "  one line: $env:PATH = x; python scripts/smoke_test.py\n"
        )
        self.assertEqual(invoking_line_numbers(sample), [2, 4])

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
        before = _fingerprint(self.world.vault)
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
        self.assertEqual(_write_count(before, _fingerprint(self.world.vault)), 0)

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
                self._refuse_route("plain-" + ascii(value), env)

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
                self._refuse_route("sentinel-" + ascii(value), env)

    def test_disposable_copy_is_not_refused_for_scratch_temp(self) -> None:
        """Must-not-fire: a scratch temp outside the pointer vault, copy set."""
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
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
                _out, err = proc.communicate(timeout=20)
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


class TempOverlapScriptTests(_Case):
    def test_tmpdir_temp_and_tmp_overlap_refuse(self) -> None:
        cases = (
            ("TMPDIR", str(self.world.vault)),
            ("TEMP", str(self.world.notes)),
            ("TMP", str(self.world.parent)),
        )
        for key, temp in cases:
            with self.subTest(key=key):
                extra = {"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)}
                extra[key] = temp
                env = self.world.env(vault_dir=str(self.world.copy), extra=extra)
                self._refuse_route("overlap-" + key, env)

    def test_tmpdir_notes_and_deep_subdir_refuse(self) -> None:
        deep = self.world.notes / "a" / "b"
        deep.mkdir(parents=True)
        cases = (
            ("notes-copy", str(self.world.notes), str(self.world.copy)),
            ("notes-equal", str(self.world.notes), str(self.world.vault)),
            ("deep-copy", str(deep), str(self.world.copy)),
            ("deep-equal", str(deep), str(self.world.vault)),
            ("root-equal", str(self.world.vault), str(self.world.vault)),
        )
        for label, temp, vault_dir in cases:
            with self.subTest(label=label):
                env = self.world.env(
                    vault_dir=vault_dir,
                    extra={"TMPDIR": temp, "TEMP": temp, "TMP": temp},
                )
                self._refuse_route("tmpdir-" + label, env)

    def test_relative_blank_tokens_refuse_when_cwd_is_the_vault(self) -> None:
        """nil, undefined, fillers, and whitespace are relative names, not skips."""
        cases = (
            ("none-chars", "None"),
            ("null-chars", "null"),
            ("nil-chars", "nil"),
            ("nil-upper", "NIL"),
            ("undefined-chars", "undefined"),
            ("undefined-upper", "UNDEFINED"),
            ("one-space", " "),
            ("tab", "\t"),
            ("cf-bom", "\ufeff"),
            ("grapheme-joiner", "\u034f"),
            ("hangul-choseong", "\u115f"),
            ("braille-blank", "\u2800"),
            ("hangul-filler", "\u3164"),
            ("halfwidth-filler", "\uffa0"),
        )
        for label, temp in cases:
            with self.subTest(label=label):
                env = self.world.env(
                    vault_dir=str(self.world.copy),
                    extra={"TMPDIR": temp, "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
                )
                self._refuse_route("blank-" + label, env, cwd=self.world.vault)

    def test_nil_outside_the_vault_is_not_refused(self) -> None:
        """Must-not-fire neighbour: nil resolved from a cwd outside the vault."""
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": "nil", "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        before = _fingerprint(self.world.vault)
        proc = subprocess.Popen(
            [sys.executable, str(smoke_script())],
            cwd=str(self.world.scratch),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            try:
                _out, err = proc.communicate(timeout=20)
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
                env = self.world.env(
                    vault_dir=str(self.world.copy),
                    extra={"TMPDIR": temp, "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
                )
                self._refuse_route("realpath-" + label, env)

    def test_lexical_outside_symlink_resolves_inside_and_refuses(self) -> None:
        deep = self.world.notes / "nested"
        deep.mkdir()
        link = self.world.root / "looks-outside"
        link.symlink_to(deep, target_is_directory=True)
        self.assertTrue(_inside(self.world.vault, link))
        self.assertFalse(_abspath_overlap(link, self.world.vault))
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(link), "TEMP": str(link), "TMP": str(link)},
        )
        self._refuse_route("lexical-tmpdir", env)

    def test_equal_vault_and_tmpdir_refuses(self) -> None:
        """Closed: vault variable realpath equals the pointer and TMPDIR is that vault."""
        spellings = [
            ("exact", str(self.world.vault)),
            ("trailing-sep", str(self.world.vault) + os.sep),
            ("dotted", str(self.world.vault / ".." / self.world.vault.name)),
        ]
        link = self.world.root / "vault-link"
        link.symlink_to(self.world.vault, target_is_directory=True)
        spellings.append(("symlink", str(link)))
        for label, vault_dir in spellings:
            with self.subTest(label=label):
                env = self.world.env(
                    vault_dir=vault_dir,
                    extra={
                        "TMPDIR": str(self.world.vault),
                        "TEMP": str(self.world.vault),
                        "TMP": str(self.world.vault),
                    },
                )
                self._refuse_route("equal-vault-" + label, env)

    def test_notes_inside_pointer_refuses_even_with_outside_temp(self) -> None:
        env = self.world.env(
            vault_dir=str(self.world.notes),
            extra={"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        self._refuse_route("vault-var-notes", env)

    def test_vault_var_symlink_uses_realpath(self) -> None:
        """BRAIN_VAULT_DIR a symlink to notes is inside the pointer only after resolve."""
        link = self.world.root / "notes-link"
        link.symlink_to(self.world.notes, target_is_directory=True)
        self.assertFalse(_abspath_overlap(link, self.world.vault))
        self.assertEqual(link.resolve(), self.world.notes.resolve())
        self.assertTrue(_inside(self.world.vault, link))
        env = self.world.env(
            vault_dir=str(link),
            extra={"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        self._refuse_route("vault-var-realpath", env)

    def test_vault_var_equal_outside_temp_refuses(self) -> None:
        """BRAIN_VAULT_DIR realpath equals the pointer and temp sits outside it."""
        env = self.world.env(
            vault_dir=str(self.world.vault),
            extra={"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        self._refuse_route("vault-var-equal-outside-temp", env)

    def test_vault_var_notes_dotdot_refuses(self) -> None:
        """notes/.. realpaths to the vault even when temp is outside."""
        dotted = self.world.notes / ".."
        self.assertEqual(dotted.resolve(), self.world.vault.resolve())
        env = self.world.env(
            vault_dir=str(dotted),
            extra={"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        self._refuse_route("vault-var-notes-dotdot", env)

    def test_symlink_vault_var_with_notes_tmpdir_refuses(self) -> None:
        """A symlink to the vault, with TMPDIR on notes, refuses before any write."""
        link = self.world.root / "vault-var-link"
        try:
            link.symlink_to(self.world.vault, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"symlink unavailable, so this realpath case cannot be built: {exc}")
        self.assertEqual(link.resolve(), self.world.vault.resolve())
        env = self.world.env(
            vault_dir=str(link),
            extra={"TMPDIR": str(self.world.notes), "TEMP": str(self.world.notes), "TMP": str(self.world.notes)},
        )
        self._refuse_route("vault-var-symlink-tmpdir-notes", env)

    def test_case_variant_uses_one_name_on_insensitive_volume(self) -> None:
        """SecondVault and SECONDVAULT are two dirs only on a case-sensitive volume.

        A case-insensitive volume is one directory. Sameness is the device and
        inode, and a marker written through one spelling and read through the
        other. Path.resolve() is not asked to rewrite the spelling.
        """
        parent = self.world.root / "casefold"
        parent.mkdir()
        probe = parent / "SbCaseProbe"
        probe.mkdir()
        folds = (parent / "sbcaseprobe").exists()
        probe.rmdir()
        vault = parent / "SecondVault"
        vault.mkdir()
        (vault / "marker.txt").write_text("marker\n", encoding="utf-8")
        (self.world.security / "vault-path.txt").write_text(str(vault) + "\n", encoding="utf-8")
        if folds:
            other = parent / "SECONDVAULT"
            self.assertTrue(other.exists())
            self.assertEqual((other / "marker.txt").read_text(encoding="utf-8"), "marker\n")
            vault_stat = vault.stat()
            other_stat = other.stat()
            self.assertEqual((vault_stat.st_dev, vault_stat.st_ino), (other_stat.st_dev, other_stat.st_ino))
            # The pointer and the temp dir use one spelling. The guard compares
            # resolved paths and does not rewrite case. The marker above already
            # showed the other spelling is this same directory.
            (self.world.security / "vault-path.txt").write_text(str(other) + "\n", encoding="utf-8")
            env = self.world.env(
                vault_dir=str(self.world.copy),
                extra={"TMPDIR": str(other), "TEMP": str(other), "TMP": str(other)},
            )
            self._refuse_route("case-folded-secondvault", env, roots=[vault, self.world.vault])
            return
        other = parent / "SECONDVAULT"
        self.assertFalse(other.exists())
        other.mkdir()
        (other / "keep.txt").write_text("keep\n", encoding="utf-8")
        vault_stat = vault.stat()
        other_stat = other.stat()
        self.assertNotEqual((vault_stat.st_dev, vault_stat.st_ino), (other_stat.st_dev, other_stat.st_ino))
        self.assertFalse((other / "marker.txt").exists())
        self.assertFalse((vault / "keep.txt").exists())
        neighbour = parent / "SecondVaults"
        neighbour.mkdir()
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(vault), "TEMP": str(vault), "TMP": str(vault)},
        )
        self._refuse_route("case-sensitive-secondvault", env, roots=[vault])
        before_vault = tree_listing(vault)
        calm = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(neighbour), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        proc = subprocess.Popen(
            [sys.executable, str(smoke_script())],
            cwd=str(REPO),
            env=calm,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            try:
                _out, err = proc.communicate(timeout=20)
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
        self.assertEqual(tree_listing(vault), before_vault)
        self.assertTrue((other / "keep.txt").is_file())

    def test_notes_outside_the_pointer_is_not_refused_for_the_name(self) -> None:
        """Must-not-fire: a notes directory that is not inside the pointer vault."""
        outside = self.world.copy / "notes"
        outside.mkdir()
        env = self.world.env(
            vault_dir=str(outside),
            extra={"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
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
                _out, err = proc.communicate(timeout=20)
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


class ImportThenMainTests(_Case):
    def test_import_then_main_unset_exits_2_without_new_vault_entries(self) -> None:
        code = "import scripts.smoke_test as smoke\nsmoke.main()\n"
        env = self.world.env(vault_dir=None)
        before = _fingerprint(self.world.vault)
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(_write_count(before, _fingerprint(self.world.vault)), 0)

    def test_direct_test_call_after_import_writes_nothing(self) -> None:
        """A test function called after import refuses before mkdtemp."""
        code = (
            "import scripts.smoke_test as smoke\n"
            "smoke.test_json_vector_collection_reset_removes_stale_items()\n"
        )
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.vault), "TEMP": str(self.world.vault), "TMP": str(self.world.vault)},
        )
        before = tree_listing(self.world.vault)
        completed = self._run([sys.executable, "-c", code], env, 60)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(tree_listing(self.world.vault), before)
        print("ROUTE direct-test-call writes=0 rc=2 listing_identical=True", flush=True)

    def test_import_then_main_tmpdir_on_vault_refuses(self) -> None:
        """Temp check inside main(), not only under script entry."""
        code = "import scripts.smoke_test as smoke\nsmoke.main()\n"
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.vault), "TEMP": str(self.world.vault), "TMP": str(self.world.vault)},
        )
        before = _fingerprint(self.world.vault)
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertEqual(_write_count(before, _fingerprint(self.world.vault)), 0)


class TempRelationFamilyTests(_Case):
    def test_generated_family_both_sympy_modes(self) -> None:
        code = r"""
import builtins
import os
import random
import sys
from pathlib import Path

import scripts.smoke_vault_guard_v3 as guard

root = Path(os.environ["FAMILY_ROOT"])
rng = random.Random(20261210)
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
    deep = notes / "a" / "b"
    for path in (deep, nested, scratch, prefix, unrelated):
        path.mkdir(parents=True, exist_ok=True)
    pairs.extend((
        (scratch, pointer, False),
        (prefix, pointer, False),
        (unrelated, pointer, False),
        (pointer, pointer, True),
        (notes, pointer, True),
        (deep, pointer, True),
        (parent, nested, True),
    ))

def run():
    return [guard.temp_path_overlaps_pointer(temp, pointer) == expect for temp, pointer, expect in pairs]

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
        self.assertIn("FAMILY ok must_fire=12 must_not_fire=9 modes=2", completed.stdout)

    def test_sentinel_family_both_sympy_modes(self) -> None:
        code = r"""
import builtins
import os
import random
import sys

import scripts.smoke_vault_guard_v3 as guard

rng = random.Random(20261210)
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
    fired = [guard.brain_vault_dir_refused(value) for value in fire]
    quiet = [not guard.brain_vault_dir_refused(value) for value in calm]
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

    def test_temp_blank_fillers_family_both_sympy_modes(self) -> None:
        """Generated blank temp names fire. Prefix and suffix neighbours do not."""
        code = r"""
import builtins
import os
import random
import sys

import scripts.smoke_vault_guard_v3 as guard

rng = random.Random(20261210)
fillers = ["\u115f", "\u2800", "\u3164", "\uffa0", "\u034f"]
residues = ["nil", "undefined"]
wrappers = ["", " ", "\ufeff"]
fire = []
for residue in residues:
    for _ in range(3):
        chars = []
        for ch in residue:
            chars.append(ch.upper() if rng.randrange(2) else ch)
        token = "".join(chars)
        fire.append(rng.choice(wrappers) + token + rng.choice(wrappers))
    fire.append(residue)
for filler in fillers:
    fire.append(filler)
    fire.append(" " + filler + " ")
calm = [
    "nilpotent",
    "undefinedness",
    "define",
    "notes",
    "notebook",
    "filler",
    "blank",
    os.environ["COPY_DIR"],
]

def run():
    fired = [guard.temp_name_is_blank_token(value) for value in fire]
    quiet = [not guard.temp_name_is_blank_token(value) for value in calm]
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
    print("BLANK_MISMATCH", natural_fire, natural_calm, blocked_fire, blocked_calm)
    sys.exit(1)
print(f"BLANK_FAMILY ok must_fire={len(fire)} must_not_fire={len(calm)} modes=2")
"""
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"COPY_DIR": str(self.world.copy), "TMPDIR": str(self.world.scratch)},
        )
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        self.assertIn("BLANK_FAMILY ok must_fire=18 must_not_fire=8 modes=2", completed.stdout)

    def test_pointer_location_family_both_sympy_modes(self) -> None:
        code = r"""
import builtins
import os
import random
import sys
from pathlib import Path

import scripts.smoke_vault_guard_v3 as guard

rng = random.Random(20261210)
root = Path(os.environ["FAMILY_ROOT"])

def slots(home, xdg, local, app, custom):
    os.environ["HOME"] = str(home)
    os.environ["USERPROFILE"] = str(home)
    os.environ["XDG_STATE_HOME"] = str(xdg)
    os.environ["LOCALAPPDATA"] = str(local)
    os.environ["APPDATA"] = str(app)
    os.environ["BRAIN_SECURITY_STATE_DIR"] = str(custom)
    found = []
    for path in guard.candidate_pointer_paths():
        found.append(os.path.normcase(str(path)))
    return set(found)

def run():
    ok = []
    for _index in range(3):
        token = f"t{rng.randrange(10**6):06d}"
        home = root / f"home-{token}"
        xdg = root / f"xdg-{token}"
        local = root / f"local-{token}"
        app = root / f"app-{token}"
        custom = root / f"custom-{token}"
        neighbour = root / f"custom-{token}-nbr"
        other = root / f"other-{token}"
        for path in (home, xdg, local, app, custom, neighbour, other):
            path.mkdir(parents=True, exist_ok=True)
        found = slots(home, xdg, local, app, custom)
        must = [
            custom / "vault-path.txt",
            xdg / "SecondBrain" / "security" / "vault-path.txt",
            home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt",
            local / "SecondBrain" / "security" / "vault-path.txt",
            app / "SecondBrain" / "security" / "vault-path.txt",
        ]
        for path in must:
            ok.append(os.path.normcase(str(path)) in found)
        ok.append(os.path.normcase(str(neighbour / "vault-path.txt")) not in found)
        ok.append(os.path.normcase(str(other / "vault-path.txt")) not in found)
    return ok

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
    print("POINTER_FAMILY_MISMATCH", natural, blocked_results)
    sys.exit(1)
fires = 5 * 3
calms = 2 * 3
print(f"POINTER_FAMILY ok must_fire={fires} must_not_fire={calms} modes=2")
"""
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"FAMILY_ROOT": str(self.world.root / "pfamily"), "TMPDIR": str(self.world.scratch)},
        )
        (self.world.root / "pfamily").mkdir()
        completed = self._run([sys.executable, "-c", code], env, 30)
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        self.assertIn("POINTER_FAMILY ok must_fire=15 must_not_fire=6 modes=2", completed.stdout)


class _ReadBlock:
    """Make one file unreadable, then restore it.

    POSIX uses mode 000. Windows holds an exclusive read handle so a second
    open fails.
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
    def _isolated(self) -> Path:
        isolated = self.world.root / "isolated-security"
        isolated.mkdir(exist_ok=True)
        return isolated

    def _drop_default_pointer(self) -> None:
        pointer = self.world.security / "vault-path.txt"
        if pointer.exists() or pointer.is_symlink():
            pointer.unlink()

    def test_malformed_pointer_file_refuses(self) -> None:
        (self.world.security / "vault-path.txt").write_text("one\ntwo\n", encoding="utf-8")
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.vault), "TEMP": str(self.world.vault), "TMP": str(self.world.vault)},
        )
        self._refuse_route("rejected-malformed", env)

    def test_symlink_pointer_file_refuses(self) -> None:
        target = self.world.root / "pointer-target.txt"
        target.write_text(str(self.world.vault) + "\n", encoding="utf-8")
        pointer = self.world.security / "vault-path.txt"
        pointer.unlink()
        pointer.symlink_to(target)
        self.assertTrue(pointer.is_symlink())
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.vault), "TEMP": str(self.world.vault), "TMP": str(self.world.vault)},
        )
        self._refuse_route("rejected-symlink", env)

    def test_dangling_symlink_pointer_file_refuses(self) -> None:
        pointer = self.world.security / "vault-path.txt"
        pointer.unlink()
        pointer.symlink_to(self.world.root / "missing-pointer-target.txt")
        self.assertTrue(os.path.lexists(pointer))
        self.assertFalse(os.path.exists(pointer))
        # A usable pointer elsewhere would allow the run if the dangling file were ignored.
        xdg_pointer = self.world.xdg / "SecondBrain" / "security" / "vault-path.txt"
        xdg_pointer.parent.mkdir(parents=True, exist_ok=True)
        xdg_pointer.write_text(str(self.world.vault) + "\n", encoding="utf-8")
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        self._refuse_route("rejected-dangling", env)

    def test_dangling_symlink_only_at_home_refuses(self) -> None:
        """A broken symlink outside the security dir still counts as present.

        The security dir keeps a usable pointer and temp is outside the vault.
        Ignoring every location but the security dir would let the run proceed.
        """
        home_file = self.world.home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt"
        home_file.parent.mkdir(parents=True, exist_ok=True)
        home_file.symlink_to(self.world.root / "missing-home-pointer.txt")
        self.assertTrue(os.path.lexists(home_file))
        self.assertFalse(os.path.exists(home_file))
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        self._refuse_route("rejected-dangling-home", env)

    def test_unreadable_pointer_file_refuses(self) -> None:
        pointer = self.world.security / "vault-path.txt"
        with _ReadBlock(pointer):
            env = self.world.env(
                vault_dir=str(self.world.copy),
                extra={"TMPDIR": str(self.world.vault), "TEMP": str(self.world.vault), "TMP": str(self.world.vault)},
            )
            self._refuse_route("rejected-unreadable", env)

    def test_pointer_naming_a_non_vault_refuses(self) -> None:
        not_vault = self.world.root / "not-a-vault.txt"
        not_vault.write_text("not a directory\n", encoding="utf-8")
        (self.world.security / "vault-path.txt").write_text(str(not_vault) + "\n", encoding="utf-8")
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.vault), "TEMP": str(self.world.vault), "TMP": str(self.world.vault)},
        )
        self._refuse_route("rejected-non-vault", env)

    def test_missing_pointer_outside_temp_refuses(self) -> None:
        """No pointer file at all. Temp outside the vault still refuses, and writes nothing."""
        self._drop_default_pointer()
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.scratch), "TEMP": str(self.world.scratch), "TMP": str(self.world.scratch)},
        )
        self._refuse_route("missing-pointer-outside-temp", env)

    def test_missing_pointer_temp_on_vault_listing_unchanged(self) -> None:
        """TMPDIR, TEMP, and TMP on the vault, on notes, and deeper: refuse before mkdtemp."""
        self._drop_default_pointer()
        deep = self.world.notes / "a" / "b"
        deep.mkdir(parents=True)
        places = (
            ("vault", self.world.vault),
            ("notes", self.world.notes),
            ("deep", deep),
        )
        for label, place in places:
            with self.subTest(place=label):
                env = self.world.env(
                    vault_dir=str(self.world.copy),
                    extra={"TMPDIR": str(place), "TEMP": str(place), "TMP": str(place)},
                )
                self._refuse_route("missing-pointer-temp-" + label, env)

    def test_ci_shaped_runner_copy_is_not_a_vault_guard_refusal(self) -> None:
        """The isolated copy ci.yml and release.yml use is allowed to run.

        It is a direct child of RUNNER_TEMP named sb-ci-vault or sb-release-vault.
        The same name outside RUNNER_TEMP, a neighbour name, and a pointer at a
        different vault still refuse. Allowing the copy does not mean the live
        vault is safe, and SMOKE_TEST_OK would not mean that either.
        """
        self._drop_default_pointer()
        runner = self.world.root / "runner-temp"
        runner.mkdir()
        scratch = self.world.scratch
        for name in ("sb-ci-vault", "sb-release-vault"):
            vault = runner / name
            vault.mkdir()
            (vault / "marker.txt").write_text("ci-copy\n", encoding="utf-8")
            outside = {"TMPDIR": str(scratch), "TEMP": str(scratch), "TMP": str(scratch), "RUNNER_TEMP": str(runner)}
            env = self.world.env(vault_dir=str(vault), extra=outside)
            self._allow_route("ci-allow-missing-" + name, env, roots=[self.world.vault])
            pointer = self.world.security / "vault-path.txt"
            pointer.write_text(str(vault) + "\n", encoding="utf-8")
            self._allow_route("ci-allow-pointer-" + name, env, roots=[self.world.vault])
            parent_temp = {"TMPDIR": str(runner), "TEMP": str(runner), "TMP": str(runner), "RUNNER_TEMP": str(runner)}
            self._allow_route(
                "ci-allow-temp-parent-" + name,
                self.world.env(vault_dir=str(vault), extra=parent_temp),
                roots=[self.world.vault],
            )
            pointer.unlink()
        cache = self.world.security / "embed-cache.sqlite3"
        if cache.exists():
            cache.unlink()
        elsewhere = self.world.root / "sb-ci-vault"
        elsewhere.mkdir()
        (elsewhere / "marker.txt").write_text("not-runner\n", encoding="utf-8")
        self._refuse_route(
            "ci-name-outside-runner-temp",
            self.world.env(
                vault_dir=str(elsewhere),
                extra={
                    "TMPDIR": str(scratch),
                    "TEMP": str(scratch),
                    "TMP": str(scratch),
                    "RUNNER_TEMP": str(runner),
                },
            ),
            roots=[elsewhere, self.world.vault],
        )
        neighbour = runner / "sb-ci-vaults"
        neighbour.mkdir()
        self._refuse_route(
            "ci-neighbour-name",
            self.world.env(
                vault_dir=str(neighbour),
                extra={
                    "TMPDIR": str(scratch),
                    "TEMP": str(scratch),
                    "TMP": str(scratch),
                    "RUNNER_TEMP": str(runner),
                },
            ),
            roots=[neighbour, self.world.vault],
        )
        real = runner / "sb-ci-vault"
        (self.world.security / "vault-path.txt").write_text(str(self.world.vault) + "\n", encoding="utf-8")
        self._refuse_route(
            "ci-copy-with-other-pointer",
            self.world.env(
                vault_dir=str(real),
                extra={
                    "TMPDIR": str(scratch),
                    "TEMP": str(scratch),
                    "TMP": str(scratch),
                    "RUNNER_TEMP": str(runner),
                },
            ),
            roots=[real, self.world.vault],
        )

    def test_ci_shaped_copy_tmpdir_on_itself_writes_nothing(self) -> None:
        """TMPDIR on the CI copy, on notes, or deeper still exits 2 before any write."""
        self._drop_default_pointer()
        runner = self.world.root / "runner-temp"
        runner.mkdir()
        vault = runner / "sb-ci-vault"
        notes = vault / "notes"
        deep = notes / "a" / "b"
        deep.mkdir(parents=True)
        (vault / "marker.txt").write_text("ci-copy\n", encoding="utf-8")
        places = (("vault", vault), ("notes", notes), ("deep", deep))
        for label, place in places:
            with self.subTest(place=label):
                env = self.world.env(
                    vault_dir=str(vault),
                    extra={
                        "RUNNER_TEMP": str(runner),
                        "TMPDIR": str(place),
                        "TEMP": str(place),
                        "TMP": str(place),
                    },
                )
                self._refuse_route("ci-tmpdir-" + label, env, roots=[vault])
        pointer = self.world.security / "vault-path.txt"
        pointer.write_text(str(vault) + "\n", encoding="utf-8")
        self._refuse_route(
            "ci-pointer-tmpdir-vault",
            self.world.env(
                vault_dir=str(vault),
                extra={
                    "RUNNER_TEMP": str(runner),
                    "TMPDIR": str(vault),
                    "TEMP": str(vault),
                    "TMP": str(vault),
                },
            ),
            roots=[vault],
        )

    def test_symlink_pointer_refuses_without_o_nofollow(self) -> None:
        """The guard does not expect SystemExit from os.open(O_NOFOLLOW).

        Windows has no O_NOFOLLOW. Refusal comes from lstat seeing the symlink.
        If this process cannot create a symlink, the test skips with that reason.
        """
        pointer = self.world.security / "vault-path.txt"
        pointer.unlink()
        try:
            pointer.symlink_to(self.world.root / "missing-o-nofollow-target.txt")
        except OSError as exc:
            self.skipTest(
                "symlink unavailable, so the Windows lstat check cannot be exercised here: " + str(exc)
            )
        self.assertTrue(os.path.lexists(pointer))
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(self.world.vault), "TEMP": str(self.world.vault), "TMP": str(self.world.vault)},
        )
        self._refuse_route("symlink-without-o-nofollow", env)


class HiddenPointerRouteTests(_Case):
    def _isolated(self) -> Path:
        isolated = self.world.root / "isolated-security"
        isolated.mkdir(exist_ok=True)
        return isolated

    def _drop_default_pointer(self) -> None:
        pointer = self.world.security / "vault-path.txt"
        if pointer.exists() or pointer.is_symlink():
            pointer.unlink()

    def _plant(self, path: Path, text: str | None = None) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text((str(self.world.vault) + "\n") if text is None else text, encoding="utf-8")

    def test_pointer_invisible_from_env_refuses(self) -> None:
        """No candidate pointer is visible. TMPDIR on the vault must not be written."""
        self._drop_default_pointer()
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(self._isolated()),
                "TMPDIR": str(self.world.vault),
                "TEMP": str(self.world.vault),
                "TMP": str(self.world.vault),
            },
        )
        self._refuse_route("pointer-invisible", env)

    def test_faked_home_malformed_pointer_refuses(self) -> None:
        """HOME holds a malformed pointer and the security dir is an empty redirect."""
        self._drop_default_pointer()
        self._plant(
            self.world.home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt",
            "one\ntwo\n",
        )
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(self._isolated()),
                "TMPDIR": str(self.world.vault),
                "TEMP": str(self.world.vault),
                "TMP": str(self.world.vault),
            },
        )
        self._refuse_route("faked-home-malformed", env)

    def test_faked_home_pointer_refuses(self) -> None:
        self._drop_default_pointer()
        self._plant(self.world.home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt")
        isolated = self._isolated()
        for label, vault_dir in (("copy", str(self.world.copy)), ("equal", str(self.world.vault))):
            with self.subTest(label=label):
                env = self.world.env(
                    vault_dir=vault_dir,
                    extra={
                        "BRAIN_SECURITY_STATE_DIR": str(isolated),
                        "TMPDIR": str(self.world.vault),
                        "TEMP": str(self.world.vault),
                        "TMP": str(self.world.vault),
                    },
                )
                self._refuse_route("faked-home-" + label, env)

    def test_xdg_elsewhere_pointer_refuses(self) -> None:
        self._drop_default_pointer()
        elsewhere = self.world.root / "xdg-elsewhere"
        self._plant(elsewhere / "SecondBrain" / "security" / "vault-path.txt")
        isolated = self._isolated()
        for label, vault_dir in (("copy", str(self.world.copy)), ("equal", str(self.world.vault))):
            with self.subTest(label=label):
                env = self.world.env(
                    vault_dir=vault_dir,
                    extra={
                        "BRAIN_SECURITY_STATE_DIR": str(isolated),
                        "XDG_STATE_HOME": str(elsewhere),
                        "TMPDIR": str(self.world.vault),
                        "TEMP": str(self.world.vault),
                        "TMP": str(self.world.vault),
                    },
                )
                self._refuse_route("xdg-elsewhere-" + label, env)

    def test_redirected_custom_dir_malformed_refuses(self) -> None:
        """Malformed custom pointer refuses even when XDG has a usable pointer and temp is outside.

        Ignoring the custom dir would see only the usable pointer and let the run proceed.
        """
        self._drop_default_pointer()
        self._plant(self.world.xdg / "SecondBrain" / "security" / "vault-path.txt")
        custom = self.world.root / "custom-security"
        self._plant(custom / "vault-path.txt", "one\ntwo\n")
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(custom),
                "TMPDIR": str(self.world.scratch),
                "TEMP": str(self.world.scratch),
                "TMP": str(self.world.scratch),
            },
        )
        self._refuse_route("redirected-custom-dir-malformed", env)

    def test_redirected_custom_dir_dangling_symlink_refuses(self) -> None:
        self._drop_default_pointer()
        custom = self.world.root / "custom-security-link"
        custom.mkdir()
        pointer = custom / "vault-path.txt"
        pointer.symlink_to(self.world.root / "missing-custom-pointer.txt")
        self.assertTrue(os.path.lexists(pointer))
        self.assertFalse(os.path.exists(pointer))
        env = self.world.env(
            vault_dir=str(self.world.vault),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(custom),
                "TMPDIR": str(self.world.vault),
                "TEMP": str(self.world.vault),
                "TMP": str(self.world.vault),
            },
        )
        self._refuse_route("redirected-custom-dir-dangling", env)

    def test_redirected_custom_dir_valid_pointer_refuses(self) -> None:
        self._drop_default_pointer()
        custom = self.world.root / "custom-security-valid"
        self._plant(custom / "vault-path.txt")
        for label, vault_dir in (("copy", str(self.world.copy)), ("equal", str(self.world.vault))):
            with self.subTest(label=label):
                env = self.world.env(
                    vault_dir=vault_dir,
                    extra={
                        "BRAIN_SECURITY_STATE_DIR": str(custom),
                        "TMPDIR": str(self.world.vault),
                        "TEMP": str(self.world.vault),
                        "TMP": str(self.world.vault),
                    },
                )
                self._refuse_route("redirected-custom-dir-" + label, env)

    def test_userprofile_when_home_unset_refuses(self) -> None:
        self._drop_default_pointer()
        self._plant(self.world.home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt")
        isolated = self._isolated()
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(isolated),
                "TMPDIR": str(self.world.vault),
                "TEMP": str(self.world.vault),
                "TMP": str(self.world.vault),
            },
        )
        env.pop("HOME", None)
        self.assertNotIn("HOME", env)
        self.assertEqual(env["USERPROFILE"], str(self.world.home))
        self._refuse_route("userprofile", env)

    def test_localappdata_only_pointer_refuses(self) -> None:
        self._drop_default_pointer()
        local = self.world.root / "LocalAppData"
        self._plant(local / "SecondBrain" / "security" / "vault-path.txt")
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(self._isolated()),
                "LOCALAPPDATA": str(local),
                "TMPDIR": str(self.world.vault),
                "TEMP": str(self.world.vault),
                "TMP": str(self.world.vault),
            },
        )
        self._refuse_route("localappdata", env)

    def test_localappdata_pointer_allows_copy_when_temp_is_outside(self) -> None:
        """Deleting the LOCALAPPDATA lookup must fail this test: the run would refuse."""
        self._drop_default_pointer()
        local = self.world.root / "LocalAppDataOnly"
        self._plant(local / "SecondBrain" / "security" / "vault-path.txt")
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(self._isolated()),
                "LOCALAPPDATA": str(local),
                "TMPDIR": str(self.world.scratch),
                "TEMP": str(self.world.scratch),
                "TMP": str(self.world.scratch),
            },
        )
        self._allow_route("localappdata-copy-outside-temp", env)

    def test_appdata_only_pointer_refuses(self) -> None:
        self._drop_default_pointer()
        roaming = self.world.root / "AppDataRoaming"
        self._plant(roaming / "SecondBrain" / "security" / "vault-path.txt")
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(self._isolated()),
                "APPDATA": str(roaming),
                "TMPDIR": str(self.world.vault),
                "TEMP": str(self.world.vault),
                "TMP": str(self.world.vault),
            },
        )
        self._refuse_route("appdata", env)

    def test_windows_appdata_local_layout_refuses(self) -> None:
        self._drop_default_pointer()
        local = self.world.root / "AppData" / "Local"
        self._plant(local / "SecondBrain" / "security" / "vault-path.txt")
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(self._isolated()),
                "LOCALAPPDATA": str(local),
                "TMPDIR": str(self.world.vault),
                "TEMP": str(self.world.vault),
                "TMP": str(self.world.vault),
            },
        )
        self._refuse_route("windows-appdata-local", env)

    @unittest.skipUnless(os.name == "nt", "HOME/AppData/Local fallback is Windows-only")
    def test_windows_localappdata_unset_uses_home_appdata_local(self) -> None:
        self._drop_default_pointer()
        self._plant(self.world.home / "AppData" / "Local" / "SecondBrain" / "security" / "vault-path.txt")
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(self._isolated()),
                "TMPDIR": str(self.world.vault),
                "TEMP": str(self.world.vault),
                "TMP": str(self.world.vault),
            },
        )
        env.pop("LOCALAPPDATA", None)
        self._refuse_route("windows-home-appdata-local", env)


class ScratchPlacementTests(_Case):
    def test_scratch_for_vault_subdir_and_lexical_link_stays_outside(self) -> None:
        deep = self.world.notes / "a" / "b"
        deep.mkdir(parents=True)
        link = self.world.root / "scratch-looks-outside"
        link.symlink_to(deep, target_is_directory=True)
        self.assertTrue(_inside(self.world.vault, link))
        self.assertFalse(_abspath_overlap(link, self.world.vault))
        before = _fingerprint(self.world.vault)
        code = (
            "from pathlib import Path\n"
            "from scripts.smoke_vault_guard_v3 import make_scratch_dir, realpath_inside\n"
            "made = Path(make_scratch_dir('sb-svg3-child-'))\n"
            "made.joinpath('marker.txt').write_text('x\\n', encoding='utf-8')\n"
            "vault = Path(%r)\n"
            "print('INSIDE' if realpath_inside(made, vault) else 'OUTSIDE')\n"
            "print(made)\n"
        ) % str(self.world.vault)
        for label, raw in (
            ("notes", self.world.notes),
            ("deep", deep),
            ("lexical", link),
            ("root", self.world.vault),
        ):
            with self.subTest(label=label):
                env = self.world.env(
                    vault_dir=str(self.world.vault),
                    extra={"TMPDIR": str(raw), "TEMP": str(raw), "TMP": str(raw)},
                )
                completed = self._run([sys.executable, "-c", code], env, 30)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertIn("OUTSIDE", completed.stdout)
        names = _write_names(before, _fingerprint(self.world.vault))
        print(f"ROUTE scratch-subdir writes={len(names)} names={names}", flush=True)
        self.assertEqual(names, [])

    def test_harness_temp_dir_is_outside_a_notes_tmpdir(self) -> None:
        from scripts.test_all import _harness_temp_dir

        before = _fingerprint(self.world.vault)
        saved = {key: os.environ.get(key) for key in ("TMPDIR", "TEMP", "TMP", "BRAIN_VAULT_DIR")}
        try:
            os.environ["BRAIN_VAULT_DIR"] = str(self.world.vault)
            os.environ["TMPDIR"] = str(self.world.notes)
            os.environ["TEMP"] = str(self.world.notes)
            os.environ["TMP"] = str(self.world.notes)
            tempfile.tempdir = None
            chosen = _harness_temp_dir()
        finally:
            tempfile.tempdir = None
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        self.assertIsNotNone(chosen)
        self.assertFalse(_inside(self.world.vault, Path(str(chosen))))
        self.assertEqual(_write_names(before, _fingerprint(self.world.vault)), [])


_DISPOSABLE_MARK = "disposable-copy.mark"
_DISPOSABLE_MARK_BYTES = b"disposable-copy\n"
_LOCK_PATHS = [".sidecar", ".sidecar/vector-rebuild.lock"]


class RedTeamRound1Tests(_Case):
    def _drop_default_pointer(self) -> None:
        pointer = self.world.security / "vault-path.txt"
        if pointer.exists() or pointer.is_symlink():
            pointer.unlink()

    def _plant_pointer(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_decoy_home_moved(self) -> None:
        """A HOME pointer aimed at a copy does not make an unmarked vault safe."""
        self._drop_default_pointer()
        home_pointer = self.world.home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt"
        self._plant_pointer(home_pointer, str(self.world.copy) + "\n")
        isolated = self.world.root / "isolated-security"
        isolated.mkdir()
        env = self.world.env(
            vault_dir=str(self.world.vault),
            extra={
                "BRAIN_SECURITY_STATE_DIR": str(isolated),
                "TMPDIR": str(self.world.scratch),
                "TEMP": str(self.world.scratch),
                "TMP": str(self.world.scratch),
            },
        )
        self._refuse_route("decoy-home-moved", env, roots=[self.world.vault])

    def test_decoy_pointer_real_vault(self) -> None:
        """A pointer that names a different directory does not bless an unmarked vault."""
        self._drop_default_pointer()
        self._plant_pointer(self.world.security / "vault-path.txt", str(self.world.copy) + "\n")
        env = self.world.env(
            vault_dir=str(self.world.vault),
            extra={
                "TMPDIR": str(self.world.scratch),
                "TEMP": str(self.world.scratch),
                "TMP": str(self.world.scratch),
            },
        )
        self._refuse_route("decoy-pointer-real-vault", env, roots=[self.world.vault])

    def test_ci_pointer_vault_local(self) -> None:
        """RUNNER_TEMP and the name sb-ci-vault do not unlock a pointer vault."""
        runner = self.world.root / "runner-temp"
        runner.mkdir()
        vault = runner / "sb-ci-vault"
        vault.mkdir()
        (vault / "marker.txt").write_text("marker\n", encoding="utf-8")
        self._drop_default_pointer()
        self._plant_pointer(self.world.security / "vault-path.txt", str(vault) + "\n")
        env = self.world.env(
            vault_dir=str(vault),
            extra={
                "RUNNER_TEMP": str(runner),
                "TMPDIR": str(self.world.scratch),
                "TEMP": str(self.world.scratch),
                "TMP": str(self.world.scratch),
            },
        )
        self._refuse_route("ci-pointer-vault-local", env, roots=[vault])

    def test_ci_unmarked_no_pointer_local(self) -> None:
        """The same CI-shaped env with no pointer still refuses an unmarked directory."""
        runner = self.world.root / "runner-temp"
        runner.mkdir()
        vault = runner / "sb-ci-vault"
        vault.mkdir()
        (vault / "marker.txt").write_text("marker\n", encoding="utf-8")
        self._drop_default_pointer()
        env = self.world.env(
            vault_dir=str(vault),
            extra={
                "RUNNER_TEMP": str(runner),
                "TMPDIR": str(self.world.scratch),
                "TEMP": str(self.world.scratch),
                "TMP": str(self.world.scratch),
            },
        )
        self._refuse_route("ci-unmarked-no-pointer-local", env, roots=[vault])

    def test_symlink_loop_tmpdir(self) -> None:
        """A TMPDIR symlink loop refuses with rc 2 and no traceback."""
        first = self.world.root / "loop-a"
        second = self.world.root / "loop-b"
        try:
            first.symlink_to(second)
            second.symlink_to(first)
        except OSError as exc:
            self.skipTest("symlink unavailable, so a loop cannot be built: " + str(exc))
        env = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(first), "TEMP": str(first), "TMP": str(first)},
        )
        before = tree_listing(self.world.vault)
        completed = self._run([sys.executable, str(smoke_script())], env, 30)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)
        self.assertNotIn(str(first), completed.stderr)
        self.assertEqual(tree_listing(self.world.vault), before)

    def test_symlink_loop_vaultdir(self) -> None:
        """A BRAIN_VAULT_DIR symlink loop refuses with rc 2 and no traceback."""
        first = self.world.root / "vault-loop-a"
        second = self.world.root / "vault-loop-b"
        try:
            first.symlink_to(second)
            second.symlink_to(first)
        except OSError as exc:
            self.skipTest("symlink unavailable, so a loop cannot be built: " + str(exc))
        env = self.world.env(
            vault_dir=str(first),
            extra={
                "TMPDIR": str(self.world.scratch),
                "TEMP": str(self.world.scratch),
                "TMP": str(self.world.scratch),
            },
        )
        before = tree_listing(self.world.vault)
        completed = self._run([sys.executable, str(smoke_script())], env, 30)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertIn(_REFUSAL, completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)
        self.assertNotIn(str(first), completed.stderr)
        self.assertEqual(tree_listing(self.world.vault), before)

    def test_case_spelling_vault_and_vault_upper(self) -> None:
        """vault and VAULT are one directory on a case-insensitive volume."""
        parent = self.world.root / "spell"
        parent.mkdir()
        probe = parent / "Aa"
        probe.mkdir()
        folds = (parent / "aa").exists()
        probe.rmdir()
        if not folds:
            self.skipTest(
                f"case-sensitive volume on {sys.platform}: vault and VAULT are different directories"
            )
        vault = parent / "vault"
        vault.mkdir()
        (vault / "marker.txt").write_text("marker\n", encoding="utf-8")
        other = parent / "VAULT"
        self.assertTrue(other.exists())
        self.assertEqual((other / "marker.txt").read_text(encoding="utf-8"), "marker\n")
        vault_stat = vault.stat()
        other_stat = other.stat()
        self.assertEqual((vault_stat.st_dev, vault_stat.st_ino), (other_stat.st_dev, other_stat.st_ino))
        self._drop_default_pointer()
        self._plant_pointer(self.world.security / "vault-path.txt", str(vault) + "\n")
        before = tree_listing(vault)
        env = self.world.env(
            vault_dir=str(other),
            extra={
                "TMPDIR": str(self.world.scratch),
                "TEMP": str(self.world.scratch),
                "TMP": str(self.world.scratch),
            },
        )
        self._refuse_route("case-spelling-vaultdir", env, roots=[vault])
        env_temp = self.world.env(
            vault_dir=str(self.world.copy),
            extra={"TMPDIR": str(other), "TEMP": str(other), "TMP": str(other)},
        )
        self._refuse_route("case-spelling-tmpdir", env_temp, roots=[vault])
        self.assertEqual(tree_listing(vault), before)

    def test_tmpdir_symlink_flip_writes_nothing_in_the_pointer_vault(self) -> None:
        """Flipping TMPDIR between scratch and the pointer vault writes 0 vault paths."""
        link = self.world.root / "flip-temp"
        try:
            link.symlink_to(self.world.scratch, target_is_directory=True)
        except OSError as exc:
            self.skipTest("symlink unavailable, so the temp flip cannot be built: " + str(exc))
        mark = self.world.copy / _DISPOSABLE_MARK
        mark.write_bytes(_DISPOSABLE_MARK_BYTES)
        stop = threading.Event()

        def point(target: Path) -> None:
            nxt = self.world.root / "flip-temp-next"
            if nxt.is_symlink() or nxt.exists():
                nxt.unlink()
            nxt.symlink_to(target, target_is_directory=True)
            os.replace(nxt, link)

        def flip() -> None:
            targets = (self.world.scratch, self.world.notes)
            index = 0
            while not stop.is_set():
                point(targets[index % 2])
                index += 1

        flipper = threading.Thread(target=flip, daemon=True)
        flipper.start()
        before = tree_listing(self.world.vault)
        codes: list[int] = []
        lock = threading.Lock()

        def one_run() -> None:
            env = self.world.env(
                vault_dir=str(self.world.copy),
                extra={"TMPDIR": str(link), "TEMP": str(link), "TMP": str(link)},
            )
            completed = self._run([sys.executable, str(smoke_script())], env, 60)
            with lock:
                codes.append(completed.returncode)

        workers = []
        try:
            for _ in range(8):
                thread = threading.Thread(target=lambda: [one_run() for _ in range(25)])
                workers.append(thread)
                thread.start()
            for thread in workers:
                thread.join()
        finally:
            stop.set()
            flipper.join(timeout=5)
        after = tree_listing(self.world.vault)
        rc2 = sum(1 for code in codes if code == 2)
        rc0 = sum(1 for code in codes if code == 0)
        other = [code for code in codes if code not in (0, 2)]
        print(
            f"RACE runs={len(codes)} workers=8 rc2={rc2} rc0={rc0} rc_other={other} vault_listing_identical={before == after}",
            flush=True,
        )
        self.assertEqual(other, [])
        self.assertEqual(before, after)
        self.assertEqual(len(codes), 200)


def _mutate_411(source: str) -> str:
    old = "    temp_r = temp.expanduser().resolve()\n    pointer_r = pointer.expanduser().resolve()\n"
    new = "    temp_r = temp.expanduser().absolute()\n    pointer_r = pointer.expanduser().absolute()\n"
    if source.count(old) != 1:
        raise AssertionError("411 anchor missing")
    return source.replace(old, new, 1)


def _mutate_root_only(source: str) -> str:
    old = (
        "    # INSIDE-POINTER: a subdirectory such as notes overlaps.\n"
        "    try:\n"
        "        temp_r.relative_to(pointer_r)\n"
        "        return True\n"
        "    except ValueError:\n"
        "        pass\n"
    )
    if source.count(old) != 1:
        raise AssertionError("root-only anchor missing")
    return source.replace(old, "", 1)


def _mutate_exists(source: str) -> str:
    old = "        if not os.path.lexists(path):  # LEXISTS-NOT-EXISTS: a broken symlink still counts.\n"
    new = "        if not os.path.exists(path):  # LEXISTS-NOT-EXISTS: a broken symlink still counts.\n"
    if source.count(old) != 1:
        raise AssertionError("exists anchor missing")
    return source.replace(old, new, 1)


def _mutate_secdir_only(source: str) -> str:
    start = source.index("def _candidate_pointer_files()")
    end = source.index("\ndef candidate_pointer_paths()")
    replacement = (
        "def _candidate_pointer_files() -> list[Path]:\n"
        "    # CANDIDATE-POINTER-FILES: every location, not only the security-state dir.\n"
        "    override = _security_override_pointer_file()\n"
        "    if override is None:\n"
        "        return []\n"
        "    return [override]\n"
    )
    return source[:start] + replacement + source[end:]


def _mutate_localappdata(source: str) -> str:
    start = source.index("def _localappdata_pointer_file()")
    end = source.index("\ndef _appdata_pointer_file()")
    replacement = "def _localappdata_pointer_file() -> Path | None:\n    return None\n"
    return source[:start] + replacement + source[end:]


def _mutate_override_ignored(source: str) -> str:
    start = source.index("def _security_override_pointer_file()")
    end = source.index("\ndef _default_pointer_files()")
    replacement = (
        "def _security_override_pointer_file() -> Path | None:\n"
        "    # SECURITY-OVERRIDE-POINTER: a redirected custom dir still counts.\n"
        "    return None\n"
    )
    return source[:start] + replacement + source[end:]


def _mutate_equal_skip(source: str) -> str:
    old = (
        "    # VAULT-EQUALS-POINTER: the vault variable realpath is the pointer vault.\n"
        "    if ci_vault is None:\n"
        "        for pointer_r in pointers:\n"
        "            if realpath_inside(vault_path, pointer_r):\n"
        "                _refuse_vault_guard()\n"
    )
    if source.count(old) != 1:
        raise AssertionError("equal-skip anchor missing")
    return source.replace(old, "", 1)


def _mutate_missing_ok(source: str) -> str:
    old = "        _refuse_vault_guard()  # MISSING-POINTER-FAIL-CLOSED\n"
    new = "        return  # MISSING-POINTER-FAIL-CLOSED\n"
    if source.count(old) != 1:
        raise AssertionError("missing-pointer anchor missing")
    return source.replace(old, new, 1)


def _mutate_mkdtemp_after(source: str) -> str:
    old = (
        "def guarded_mkdtemp(*args: object, **kwargs: object):\n"
        "    # REFUSE-BEFORE-MKDTEMP: exit before the directory exists.\n"
        "    refuse_before_temp_write()\n"
        "    return _ORIGINAL_MKDTEMP(*args, **kwargs)\n"
    )
    new = (
        "def guarded_mkdtemp(*args: object, **kwargs: object):\n"
        "    # REFUSE-BEFORE-MKDTEMP: exit before the directory exists.\n"
        "    made = _ORIGINAL_MKDTEMP(*args, **kwargs)\n"
        "    refuse_before_temp_write()\n"
        "    return made\n"
    )
    if source.count(old) != 1:
        raise AssertionError("mkdtemp anchor missing")
    return source.replace(old, new, 1)


def _mutate_blank_skip(source: str) -> str:
    old = (
        "        # BLANK-TEMP-IS-A-NAME: nil, undefined, U+3164, U+115F, U+FFA0, and U+2800 are not skipped.\n"
        "        blank_token = temp_name_is_blank_token(temp_raw)\n"
    )
    new = (
        "        # BLANK-TEMP-IS-A-NAME: nil, U+3164, None, and whitespace are not skipped.\n"
        "        if temp_name_is_blank_token(temp_raw):\n"
        "            continue\n"
        "        blank_token = temp_name_is_blank_token(temp_raw)\n"
    )
    if source.count(old) != 1:
        raise AssertionError("blank-skip anchor missing")
    return source.replace(old, new, 1)


def _mutate_entry_only(source: str) -> str:
    hook = (
        "from scripts.smoke_vault_guard_v3 import install_temp_write_hook\n"
        "\n"
        "install_temp_write_hook()\n"
        "\n"
    )
    if source.count(hook) != 1:
        raise AssertionError("entry-only hook anchor missing")
    source = source.replace(hook, "", 1)
    old = (
        "def main():\n"
        "    # VAULT-GUARD-MAIN: import-then-main must refuse before any smoke write.\n"
        "    from scripts.smoke_vault_guard_v3 import install_smoke_guard\n"
        "\n"
        "    install_smoke_guard()\n"
    )
    new = (
        "def main():\n"
        "    # VAULT-GUARD-MAIN: import-then-main must refuse before any smoke write.\n"
        "    pass\n"
    )
    if source.count(old) != 1:
        raise AssertionError("entry-only anchor missing")
    return source.replace(old, new, 1)


class MutantTests(unittest.TestCase):
    @unittest.skipIf(os.environ.get("SB_SKIP_MUTANTS") == "1", "mutant subprocess")
    def test_mutants_are_killed_and_counts_are_asserted(self) -> None:
        mutants = (
            ("411-abspath", "scripts/smoke_vault_guard_v3.py", _mutate_411, "TempOverlapScriptTests.test_symlink_and_dotted_tmpdir_refuse"),
            ("root-only", "scripts/smoke_vault_guard_v3.py", _mutate_root_only, "TempOverlapScriptTests.test_tmpdir_notes_and_deep_subdir_refuse"),
            ("exists-not-lexists", "scripts/smoke_vault_guard_v3.py", _mutate_exists, "RejectedPointerTests.test_dangling_symlink_pointer_file_refuses"),
            ("secdir-only", "scripts/smoke_vault_guard_v3.py", _mutate_secdir_only, "RejectedPointerTests.test_dangling_symlink_only_at_home_refuses"),
            ("localappdata", "scripts/smoke_vault_guard_v3.py", _mutate_localappdata, "HiddenPointerRouteTests.test_localappdata_pointer_allows_copy_when_temp_is_outside"),
            ("override-ignored", "scripts/smoke_vault_guard_v3.py", _mutate_override_ignored, "HiddenPointerRouteTests.test_redirected_custom_dir_malformed_refuses"),
            ("equal-skip", "scripts/smoke_vault_guard_v3.py", _mutate_equal_skip, "TempOverlapScriptTests.test_vault_var_equal_outside_temp_refuses"),
            ("blank-skip", "scripts/smoke_vault_guard_v3.py", _mutate_blank_skip, "TempOverlapScriptTests.test_relative_blank_tokens_refuse_when_cwd_is_the_vault"),
            ("entry-only", "scripts/smoke_test.py", _mutate_entry_only, "ImportThenMainTests.test_import_then_main_tmpdir_on_vault_refuses"),
            ("missing-ok", "scripts/smoke_vault_guard_v3.py", _mutate_missing_ok, "RejectedPointerTests.test_missing_pointer_temp_on_vault_listing_unchanged"),
            ("mkdtemp-after", "scripts/smoke_vault_guard_v3.py", _mutate_mkdtemp_after, "ImportThenMainTests.test_direct_test_call_after_import_writes_nothing"),
        )
        loader = unittest.TestLoader()
        baseline = loader.loadTestsFromModule(sys.modules[__name__]).countTestCases()
        defined = len(re.findall(r"^\s+def test_", Path(__file__).read_text(encoding="utf-8"), re.M))
        self.assertEqual(baseline, defined)
        self.assertEqual(baseline, EXPECTED_BASELINE_TESTS)
        killed = 0
        overlay_root = Path(_mkdtemp(prefix="sb-svg3-mutant-"))
        try:
            for name, relative, mutate, expected in mutants:
                overlay = overlay_root / name
                shutil.copytree(
                    REPO / "scripts",
                    overlay / "scripts",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                )
                target = overlay / relative
                target.write_text(mutate(target.read_text(encoding="utf-8")), encoding="utf-8")
                env = os.environ.copy()
                env["PYTHONPATH"] = str(overlay)
                env["SB_SKIP_MUTANTS"] = "1"
                env["PYTHONDONTWRITEBYTECODE"] = "1"
                completed = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "unittest",
                        "scripts.smoke_vault_guard_v3_tests." + expected,
                    ],
                    cwd=str(overlay),
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=180,
                    check=False,
                )
                text = completed.stdout + "\n" + completed.stderr
                self.assertNotEqual(completed.returncode, 0, name + "\n" + text[-4000:])
                self.assertNotIn("SyntaxError", text, name)
                self.assertNotIn("IndentationError", text, name)
                self.assertRegex(text, rf"(FAIL|ERROR): .*{expected.split('.')[-1]}")
                killed += 1
                print(f"MUTANT {name} killed expected={expected} rc={completed.returncode}", flush=True)
        finally:
            shutil.rmtree(overlay_root, ignore_errors=True)
        ran = len(mutants)
        self.assertEqual(ran, 11)
        self.assertEqual(killed, 11)
        line = f"MUTANTS ran={ran} killed={killed} baseline_tests={baseline}"
        print(line, flush=True)
        self.assertEqual(line, f"MUTANTS ran=11 killed=11 baseline_tests={EXPECTED_BASELINE_TESTS}")


if __name__ == "__main__":
    unittest.main()
