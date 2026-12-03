# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Family tests for the smoke_test and speed_benchmark vault guard.

Run: python -m unittest scripts.smoke_vault_guard_tests -v
Temp dirs and a monkeypatched home only.
"""

from __future__ import annotations

import builtins
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.smoke_vault_guard as guard
from scripts.smoke_vault_guard import (
    AUTO_TOKEN,
    _cleanup_auto_dirs,
    enforce_smoke_vault_guard,
    enforce_speed_benchmark_vault,
    is_real_empty_dir,
    refusal_line,
    smoke_refusal,
    speed_refusal,
)

_ENV_KEYS = (
    "BRAIN_VAULT_DIR",
    "BRAIN_SECURITY_STATE_DIR",
    "HOME",
    "USERPROFILE",
    "XDG_DATA_HOME",
    "XDG_STATE_HOME",
    "LOCALAPPDATA",
    "RUNNER_TEMP",
    "TMPDIR",
    "TEMP",
    "TMP",
)


@contextmanager
def _sympy_blocked():
    real_import = builtins.__import__

    def _blocked(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "sympy" or str(name).startswith("sympy."):
            raise ImportError("sympy forced off")
        return real_import(name, globals, locals, fromlist, level)

    hidden = {
        key: sys.modules.pop(key)
        for key in list(sys.modules)
        if key == "sympy" or key.startswith("sympy.")
    }
    try:
        with patch("builtins.__import__", _blocked):
            yield
    finally:
        sys.modules.update(hidden)


class VaultGuardFamilyTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="sb-vault-guard-")
        base = Path(self._tmp.name)
        self.sys_temp = base / "sys-temp"
        self.outside = base / "outside"
        self.security = base / "security"
        self.home = self.outside / "home"
        self.pointer_vault = self.outside / "decoy-vault"
        self.checkout = self.outside / "checkout"
        self._main: Path | None = None
        self._wt: Path | None = None
        for path in (self.sys_temp, self.security, self.home, self.pointer_vault, self.checkout):
            path.mkdir(parents=True)
        (self.pointer_vault / "marker.txt").write_bytes(b"keep")
        (self.checkout / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
        for name in ("vault", "vault2", "fresh", "unrelated"):
            (self.sys_temp / name).mkdir()
        (self.sys_temp / "vault" / "nested").mkdir()
        (self.sys_temp / "parent" / "saved").mkdir(parents=True)
        (self.outside / "other").mkdir()
        other = self.sys_temp / "Vault"
        if other.exists() and other.samefile(self.sys_temp / "vault"):
            self.case_distinct = False
        else:
            other.mkdir()
            self.case_distinct = not other.samefile(self.sys_temp / "vault")
        os.symlink(self.sys_temp / "vault", self.sys_temp / "vault-link", target_is_directory=True)
        os.symlink(self.sys_temp / "fresh", self.sys_temp / "fresh-link", target_is_directory=True)

    def tearDown(self) -> None:
        _cleanup_auto_dirs()
        self._tmp.cleanup()

    def _installed(self) -> Path:
        if os.name == "nt":
            return self.outside / "local" / "SecondBrain" / "brain"
        if sys.platform == "darwin":
            return self.home / "Library" / "Application Support" / "SecondBrain" / "brain"
        return self.outside / "xdg" / "second-brain" / "brain"

    def _installed_env(self) -> dict[str, str]:
        if os.name == "nt":
            return {"LOCALAPPDATA": str(self.outside / "local")}
        if sys.platform == "darwin":
            return {}
        return {"XDG_DATA_HOME": str(self.outside / "xdg")}

    def _worktrees(self) -> tuple[Path, Path]:
        if self._main is not None and self._wt is not None:
            return self._main, self._wt
        main = self.outside / "main-checkout"
        wt = self.outside / "linked-worktree"
        main.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=main, check=True)
        subprocess.run(["git", "-C", str(main), "config", "user.email", "guard@example.com"], check=True)
        subprocess.run(["git", "-C", str(main), "config", "user.name", "guard"], check=True)
        subprocess.run(["git", "-C", str(main), "commit", "-q", "--allow-empty", "-m", "init"], check=True)
        subprocess.run(["git", "-C", str(main), "worktree", "add", "-q", str(wt)], check=True)
        self._main, self._wt = main, wt
        return main, wt

    def _cases(self) -> list[tuple]:
        """Generated rows: script, name, code or allow, env path, repo, pointer."""
        vault = self.sys_temp / "vault"
        main, wt = self._worktrees()
        installed = self._installed()
        rows = [
            ("smoke", "unset_pointer", "unset", None, None, self.pointer_vault),
            ("smoke", "unset_checkout", "unset", None, str(self.checkout), None),
            ("smoke", "equals_live", "equals_live_vault", str(vault), None, vault),
            ("smoke", "inside_live", "inside_live_vault", str(vault / "nested"), None, vault),
            ("smoke", "contains_live", "contains_live_vault", str(self.sys_temp / "parent"), None, self.sys_temp / "parent" / "saved"),
            ("smoke", "installed_default", "installed_default", str(installed), None, self.pointer_vault),
            ("smoke", "repo_root", "repo_root", str(self.checkout), str(self.checkout), self.pointer_vault),
            ("smoke", "repo_brain", "repo_root", str(self.checkout / "brain"), str(self.checkout), self.pointer_vault),
            ("smoke", "main_brain", "main_brain", str(main / "brain"), str(wt), self.pointer_vault),
            ("smoke", "prefix_sibling", None, str(self.sys_temp / "vault2"), None, vault),
            ("smoke", "unrelated_temp", None, str(self.sys_temp / "unrelated"), None, vault),
            ("smoke", "unrelated_outside", "not_temp", str(self.outside / "other"), None, vault),
            ("smoke", "symlink_live", "symlink", str(self.sys_temp / "vault-link"), None, vault),
            ("smoke", "symlink_fresh", "symlink", str(self.sys_temp / "fresh-link"), None, vault),
            ("smoke", "case_path", None if self.case_distinct else "equals_live_vault", str(self.sys_temp / "Vault"), None, vault),
            ("speed", "equals_live", "equals_live_vault", str(vault), None, vault),
            ("speed", "inside_live", "inside_live_vault", str(vault / "nested"), None, vault),
            ("speed", "contains_live", "contains_live_vault", str(self.sys_temp / "parent"), None, self.sys_temp / "parent" / "saved"),
            ("speed", "installed_default", "installed_default", str(installed), None, self.pointer_vault),
            ("speed", "repo_root", "repo_root", str(self.checkout), str(self.checkout), self.pointer_vault),
            ("speed", "main_brain", "main_brain", str(main / "brain"), str(wt), self.pointer_vault),
            ("speed", "prefix_sibling", None, str(self.sys_temp / "vault2"), None, vault),
            ("speed", "unrelated_temp", None, str(self.sys_temp / "unrelated"), None, vault),
            ("speed", "unrelated_outside", None, str(self.outside / "other"), None, vault),
        ]
        return rows

    def _write_pointer(self, path: Path | None) -> None:
        target = self.security / "vault-path.txt"
        if path is None:
            if target.exists():
                target.unlink()
            return
        target.write_text(str(path) + "\n", encoding="utf-8")

    def _decide(self, kind: str, brain: str | None, repo: str | None, pointer: Path | None):
        self._write_pointer(pointer)
        saved = {key: os.environ.get(key) for key in _ENV_KEYS}
        try:
            for key in _ENV_KEYS:
                os.environ.pop(key, None)
            os.environ["BRAIN_SECURITY_STATE_DIR"] = str(self.security)
            os.environ["HOME"] = str(self.home)
            os.environ["USERPROFILE"] = str(self.home)
            os.environ.update(self._installed_env())
            if brain:
                os.environ["BRAIN_VAULT_DIR"] = brain
            if kind == "smoke":
                return smoke_refusal(repo)
            return speed_refusal(repo)
        finally:
            for key in _ENV_KEYS:
                os.environ.pop(key, None)
                if saved[key] is not None:
                    os.environ[key] = saved[key]

    def _rows(self) -> list[tuple]:
        rows = []
        with patch("scripts.smoke_vault_guard.tempfile.gettempdir", return_value=str(self.sys_temp)):
            for kind, name, expect, brain, repo, pointer in self._cases():
                with self.subTest(script=kind, case=name):
                    got = self._decide(kind, brain, repo, pointer)
                    rows.append((kind, name, got))
                    self.assertEqual(got, expect)
                    if expect and pointer is not None:
                        self.assertNotIn(str(pointer), refusal_line(expect))
        self.assertEqual(len(rows), 24)
        return rows

    def test_family_matches_in_both_sympy_modes(self) -> None:
        natural = self._rows()
        with _sympy_blocked():
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401
            forced = self._rows()
        self.assertEqual(natural, forced)

    def test_auto_dir_is_empty_real_and_a_symlink_is_not(self) -> None:
        path = tempfile.mkdtemp(prefix="sb-empty-", dir=self.sys_temp)
        self.addCleanup(shutil.rmtree, path, True)
        self.assertTrue(is_real_empty_dir(path))
        (Path(path) / "file.txt").write_text("x", encoding="utf-8")
        self.assertFalse(is_real_empty_dir(path))
        link = self.sys_temp / "not-a-real-dir"
        os.symlink(path, link, target_is_directory=True)
        self.assertFalse(is_real_empty_dir(str(link)))

    def test_speed_unset_autosets_without_touching_decoy_in_both_modes(self) -> None:
        def check() -> None:
            self._write_pointer(self.pointer_vault)
            saved = {key: os.environ.get(key) for key in _ENV_KEYS}
            hits: list[str] = []
            decoy = str(self.pointer_vault)

            def hook(event, args):
                for arg in args:
                    if isinstance(arg, bytes):
                        arg = arg.decode("utf-8", "surrogateescape")
                    elif isinstance(arg, os.PathLike):
                        arg = os.fspath(arg)
                    if event not in {"open", "os.listdir"}:
                        continue
                    if isinstance(arg, str) and (os.path.normcase(os.path.normpath(arg)) == os.path.normcase(decoy) or os.path.normcase(os.path.normpath(arg)).startswith(os.path.normcase(decoy) + os.sep)):
                        hits.append(event)

            try:
                for key in _ENV_KEYS:
                    os.environ.pop(key, None)
                os.environ["BRAIN_SECURITY_STATE_DIR"] = str(self.security)
                os.environ["HOME"] = str(self.home)
                os.environ["USERPROFILE"] = str(self.home)
                os.environ.update(self._installed_env())
                before = (self.pointer_vault.stat().st_mtime_ns, (self.pointer_vault / "marker.txt").read_bytes())
                if os.name != "nt":
                    os.chmod(self.pointer_vault, 0)
                sys.addaudithook(hook)
                out, err = StringIO(), StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    enforce_speed_benchmark_vault()
                text = err.getvalue().strip()
                self.assertEqual(text, AUTO_TOKEN)
                self.assertNotIn(AUTO_TOKEN, out.getvalue())
                self.assertNotIn("decoy-vault", text)
                vault = Path(os.environ["BRAIN_VAULT_DIR"])
                self.assertTrue(is_real_empty_dir(str(vault)))
                self.assertEqual(hits, [])
                if os.name != "nt":
                    os.chmod(self.pointer_vault, 0o700)
                self.assertEqual(self.pointer_vault.stat().st_mtime_ns, before[0])
                self.assertEqual((self.pointer_vault / "marker.txt").read_bytes(), before[1])
            finally:
                if os.name != "nt":
                    os.chmod(self.pointer_vault, 0o700)
                for key in _ENV_KEYS:
                    os.environ.pop(key, None)
                    if saved[key] is not None:
                        os.environ[key] = saved[key]
                _cleanup_auto_dirs()

        check()
        with _sympy_blocked():
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401
            check()

    def _child_env(self, work: Path) -> dict[str, str]:
        env = os.environ.copy()
        for key in ("BRAIN_VAULT_DIR", "BRAIN_SECURITY_STATE_DIR"):
            env.pop(key, None)
        env["BRAIN_SECURITY_STATE_DIR"] = str(work / "security")
        env["HOME"] = str(work / "home")
        env["USERPROFILE"] = str(work / "home")
        env["SB_REPO"] = str(ROOT)
        env["SB_DECOY"] = str(work / "decoy")
        env["SB_REPORT"] = str(work / "report.txt")
        return env

    def _run_child(self, script: str, work: Path) -> subprocess.CompletedProcess[str]:
        wrap = work / "wrap.py"
        wrap.write_text(
            "import os, sys, runpy\n"
            "from pathlib import Path\n"
            "repo = Path(os.environ['SB_REPO'])\n"
            "decoy = os.path.normcase(os.path.normpath(os.environ['SB_DECOY']))\n"
            "hits = []\n"
            "def hook(event, args):\n"
            "    for arg in args:\n"
            "        if isinstance(arg, bytes):\n"
            "            arg = arg.decode('utf-8', 'surrogateescape')\n"
            "        elif hasattr(arg, '__fspath__'):\n"
            "            arg = os.fspath(arg)\n"
            "        if event not in {'open', 'os.listdir'} or not isinstance(arg, str):\n"
            "            continue\n"
            "        norm = os.path.normcase(os.path.normpath(arg))\n"
            "        if norm == decoy or norm.startswith(decoy + os.sep):\n"
            "            hits.append(event)\n"
            "sys.addaudithook(hook)\n"
            "sys.path.insert(0, str(repo))\n"
            "try:\n"
            "    runpy.run_path(str(repo / 'scripts' / os.environ['SB_SCRIPT']), run_name='__main__')\n"
            "    code = 0\n"
            "except SystemExit as exc:\n"
            "    code = exc.code if isinstance(exc.code, int) else 1\n"
            "config = 'CONFIG_IMPORTED' if 'scripts.config' in sys.modules else 'CONFIG_ABSENT'\n"
            "resolved = 'RESOLVED_OTHER'\n"
            "if 'scripts.config' in sys.modules:\n"
            "    import scripts.config as cfg\n"
            "    brain = os.path.normcase(os.path.realpath(cfg.BRAIN_DIR))\n"
            "    vault = os.path.normcase(os.path.realpath(os.environ.get('BRAIN_VAULT_DIR', '')))\n"
            "    resolved = 'RESOLVED_TEMP' if brain == vault and brain != decoy else 'RESOLVED_OTHER'\n"
            "Path(os.environ['SB_REPORT']).write_text(os.environ.get('BRAIN_VAULT_DIR', '') + '\\n', encoding='utf-8')\n"
            "sys.stdout.write(config + '\\n' + resolved + '\\n' + ('HITS ' + str(len(hits))) + '\\n')\n"
            "raise SystemExit(code)\n",
            encoding="utf-8",
        )
        env = self._child_env(work)
        env["SB_SCRIPT"] = script
        return subprocess.run(
            [sys.executable, str(wrap)],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
        )

    def test_subprocesses_in_both_sympy_modes(self) -> None:
        def check() -> None:
            self._smoke_subprocess()

        check()
        with _sympy_blocked():
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401
            check()

    def _smoke_subprocess(self) -> None:
        work = Path(tempfile.mkdtemp(prefix="sb-smoke-child-"))
        try:
            decoy = work / "decoy"
            decoy.mkdir()
            (decoy / "marker.txt").write_bytes(b"same")
            (work / "security").mkdir()
            (work / "home").mkdir()
            (work / "security" / "vault-path.txt").write_text(str(decoy) + "\n", encoding="utf-8")
            before = (decoy.stat().st_mtime_ns, sorted(os.listdir(decoy)), (decoy / "marker.txt").read_bytes())
            if os.name != "nt":
                os.chmod(decoy, 0)
            proc = self._run_child("smoke_test.py", work)
            if os.name != "nt":
                os.chmod(decoy, 0o700)
            self.assertEqual(proc.returncode, 2, proc.stderr[-2000:])
            self.assertIn("CONFIG_ABSENT", proc.stdout)
            self.assertIn("HITS 0", proc.stdout)
            self.assertIn(refusal_line("unset"), proc.stdout)
            self.assertNotIn(str(decoy), proc.stdout)
            self.assertNotIn(str(decoy), proc.stderr)
            self.assertEqual(decoy.stat().st_mtime_ns, before[0])
            self.assertEqual(sorted(os.listdir(decoy)), list(before[1]))
            self.assertEqual((decoy / "marker.txt").read_bytes(), before[2])
        finally:
            if os.name != "nt":
                os.chmod(work / "decoy", 0o700)
            shutil.rmtree(work, ignore_errors=True)

    def test_temp_root_symlink_and_caller_branches(self) -> None:
        """One row per refusal the mutator must not be able to delete."""
        vault = self.sys_temp / "vault"
        legit = self.outside / "legit-root"
        legit.mkdir(exist_ok=True)
        (self.home / "inside").mkdir(exist_ok=True)
        (self.checkout / "nested-copy").mkdir(exist_ok=True)
        copy = legit / "copy"
        copy.mkdir(exist_ok=True)
        parent = self.outside / "vault-parent"
        parent.mkdir(exist_ok=True)
        outside_vault = parent / "saved"
        outside_vault.mkdir(exist_ok=True)
        (parent / "sibling").mkdir(exist_ok=True)
        link_parent = self.sys_temp / "alias-parent"
        if not link_parent.exists():
            os.symlink(self.sys_temp / "fresh", link_parent, target_is_directory=True)
        rows = [
            ("temp_equal", "not_temp", str(self.sys_temp), None, self.pointer_vault, {}),
            ("runner_root", "not_temp", str(self.outside / "other"), None, vault, {"RUNNER_TEMP": "/"}),
            ("runner_home", "not_temp", str(self.home / "inside"), None, vault, {"RUNNER_TEMP": str(self.home)}),
            ("runner_relative", "not_temp", str(self.outside / "other"), None, vault, {"RUNNER_TEMP": "relative-temp"}),
            ("runner_ancestor", "not_temp", str(parent / "sibling"), None, outside_vault, {"RUNNER_TEMP": str(parent)}),
            ("runner_legit", None, str(copy), None, vault, {"RUNNER_TEMP": str(legit)}),
            ("tmpdir_root", "not_temp", str(self.outside / "other"), None, vault, {"TMPDIR": "/"}),
            ("tmpdir_legit", None, str(copy), None, vault, {"TMPDIR": str(legit)}),
            ("temp_env_root", "not_temp", str(self.outside / "other"), None, vault, {"TEMP": "/"}),
            ("temp_env_legit", None, str(copy), None, vault, {"TEMP": str(legit)}),
            ("tmp_root", "not_temp", str(self.outside / "other"), None, vault, {"TMP": "/"}),
            ("tmp_legit", None, str(copy), None, vault, {"TMP": str(legit)}),
            ("ancestor_alias", "equals_live_vault", str(self.sys_temp / "fresh"), None, link_parent, {}),
        ]
        with patch("scripts.smoke_vault_guard.tempfile.gettempdir", return_value=str(self.sys_temp)):
            for name, expect, brain, repo, pointer, extra in rows:
                with self.subTest(case=name):
                    self._write_pointer(pointer)
                    saved = {key: os.environ.get(key) for key in _ENV_KEYS}
                    try:
                        for key in _ENV_KEYS:
                            os.environ.pop(key, None)
                        os.environ["BRAIN_SECURITY_STATE_DIR"] = str(self.security)
                        os.environ["HOME"] = str(self.home)
                        os.environ["USERPROFILE"] = str(self.home)
                        os.environ["BRAIN_VAULT_DIR"] = brain
                        os.environ.update(extra)
                        got = smoke_refusal(repo)
                        self.assertEqual(got, expect)
                    finally:
                        for key in _ENV_KEYS:
                            os.environ.pop(key, None)
                            if saved[key] is not None:
                                os.environ[key] = saved[key]
            with patch("scripts.smoke_vault_guard._volume_folds_case", return_value=True):
                self._write_pointer(vault)
                saved = {key: os.environ.get(key) for key in _ENV_KEYS}
                try:
                    for key in _ENV_KEYS:
                        os.environ.pop(key, None)
                    os.environ["BRAIN_SECURITY_STATE_DIR"] = str(self.security)
                    os.environ["HOME"] = str(self.home)
                    os.environ["USERPROFILE"] = str(self.home)
                    os.environ["BRAIN_VAULT_DIR"] = str(self.sys_temp / "Vault")
                    with self.subTest(case="casefold_alias"):
                        self.assertEqual(smoke_refusal(None), "equals_live_vault")
                finally:
                    for key in _ENV_KEYS:
                        os.environ.pop(key, None)
                        if saved[key] is not None:
                            os.environ[key] = saved[key]
        # Caller-set speed refusal must go through enforce, not only speed_refusal.
        self._write_pointer(vault)
        saved = {key: os.environ.get(key) for key in _ENV_KEYS}
        try:
            for key in _ENV_KEYS:
                os.environ.pop(key, None)
            os.environ["BRAIN_SECURITY_STATE_DIR"] = str(self.security)
            os.environ["HOME"] = str(self.home)
            os.environ["USERPROFILE"] = str(self.home)
            os.environ["BRAIN_VAULT_DIR"] = str(vault)
            with self.assertRaises(SystemExit) as caught:
                with redirect_stderr(StringIO()):
                    enforce_speed_benchmark_vault()
            self.assertEqual(caught.exception.code, 2)
        finally:
            for key in _ENV_KEYS:
                os.environ.pop(key, None)
                if saved[key] is not None:
                    os.environ[key] = saved[key]

    def test_config_already_imported_refuses(self) -> None:
        work = Path(tempfile.mkdtemp(prefix="sb-sitecustom-"))
        self.addCleanup(shutil.rmtree, work, True)
        site = work / "site"
        site.mkdir()
        (site / "sitecustomize.py").write_text(
            "import sys\n"
            f"sys.path.insert(0, {str(ROOT)!r})\n"
            "import scripts.config\n",
            encoding="utf-8",
        )
        vault = work / "copy"
        vault.mkdir()
        env = os.environ.copy()
        env["PYTHONPATH"] = str(site) + os.pathsep + env.get("PYTHONPATH", "")
        env["BRAIN_VAULT_DIR"] = str(vault)
        env["BRAIN_SECURITY_STATE_DIR"] = str(work / "security")
        (work / "security").mkdir()
        env["HOME"] = str(work / "home")
        (work / "home").mkdir()
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "smoke_test.py")],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 2, proc.stderr[-1500:])
        self.assertIn(refusal_line("config_already_imported"), proc.stdout)
        self.assertNotIn(str(vault), proc.stdout)

    def test_temp_root_rejects_each_bad_kind(self) -> None:
        main, wt = self._worktrees()
        vault = self.sys_temp / "vault"
        cases = {
            "temp_relative": "relative-temp",
            "temp_missing": str(self.outside / "no-such-temp-root"),
            "temp_fs_root": "/",
            "temp_home": str(self.home),
            "temp_repo": str(self.checkout),
            "temp_main": str(main),
            "temp_vault_ancestor": str(vault.parent),
        }
        saved_home = os.environ.get("HOME")
        os.environ["HOME"] = str(self.home)
        os.environ["USERPROFILE"] = str(self.home)
        try:
            for name, raw in cases.items():
                with self.subTest(case=name):
                    self._write_pointer(vault)
                    repo = str(wt if name == "temp_main" else self.checkout)
                    self.assertIsNone(guard._trusted_temp_root(raw, repo, guard._other_key(str(vault))))
        finally:
            if saved_home is None:
                os.environ.pop("HOME", None)
            else:
                os.environ["HOME"] = saved_home
        with self.subTest(case="temp_fs_root_alone"):
            self.assertIsNone(guard._trusted_temp_root("/", str(self.checkout), None))
        os.environ["HOME"] = str(self.home)
        os.environ["USERPROFILE"] = str(self.home)
        try:
            with self.subTest(case="temp_home_alone"):
                self.assertIsNone(guard._trusted_temp_root(str(self.home), str(self.checkout), None))
        finally:
            if saved_home is None:
                os.environ.pop("HOME", None)
            else:
                os.environ["HOME"] = saved_home
        with patch("scripts.smoke_vault_guard._real", side_effect=OSError("boom")):
            with self.subTest(case="temp_oserror"):
                self.assertIsNone(guard._trusted_temp_root(str(self.sys_temp), str(self.checkout), None))
        main, wt = self._worktrees()
        real = guard._real

        def raise_for_main(path: str) -> str:
            if os.path.normcase(os.path.abspath(path)) == os.path.normcase(str(main)):
                raise OSError("main")
            return real(path)

        saved = {key: os.environ.get(key) for key in _ENV_KEYS}
        try:
            for key in _ENV_KEYS:
                os.environ.pop(key, None)
            os.environ["BRAIN_SECURITY_STATE_DIR"] = str(self.security)
            os.environ["HOME"] = str(self.home)
            os.environ["USERPROFILE"] = str(self.home)
            os.environ["BRAIN_VAULT_DIR"] = str(self.sys_temp / "unrelated")
            self._write_pointer(self.pointer_vault)
            with patch("scripts.smoke_vault_guard.tempfile.gettempdir", return_value=str(self.sys_temp)):
                with patch("scripts.smoke_vault_guard.main_checkout_root", return_value=str(main)):
                    with patch("scripts.smoke_vault_guard._real", side_effect=raise_for_main):
                        with self.subTest(case="main_oserror"):
                            self.assertEqual(smoke_refusal(str(wt)), "main_brain")
                with patch("scripts.smoke_vault_guard._recheck", return_value="not_temp"):
                    with self.subTest(case="recheck_call"):
                        self.assertEqual(smoke_refusal(None), "not_temp")
                with patch("scripts.smoke_vault_guard.os.path.realpath", side_effect=OSError("candidate")):
                    with self.subTest(case="realpath_oserror"):
                        self.assertEqual(smoke_refusal(None), "not_temp")
            os.environ.pop("BRAIN_VAULT_DIR", None)
            with patch("scripts.smoke_vault_guard.is_real_empty_dir", return_value=False):
                with self.subTest(case="auto_temp"):
                    with self.assertRaises(SystemExit):
                        with redirect_stderr(StringIO()):
                            enforce_speed_benchmark_vault()
            sys.modules["scripts.config"] = type(sys)("scripts.config")
            try:
                with self.subTest(case="speed_config"):
                    with self.assertRaises(SystemExit):
                        with redirect_stderr(StringIO()):
                            enforce_speed_benchmark_vault()
            finally:
                sys.modules.pop("scripts.config", None)
        finally:
            for key in _ENV_KEYS:
                os.environ.pop(key, None)
                if saved[key] is not None:
                    os.environ[key] = saved[key]
        sub = self.sys_temp / "rel-root"
        sub.mkdir(exist_ok=True)
        cwd = os.getcwd()
        try:
            os.chdir(self.sys_temp)
            with self.subTest(case="temp_relative_direct"):
                self.assertIsNone(guard._trusted_temp_root("rel-root", str(self.checkout), None))
        finally:
            os.chdir(cwd)
        resolved = guard._other_key(str(sub))
        self.assertIsNone(guard._recheck(str(sub), resolved, str(self.checkout), False))
        with self.subTest(case="recheck_symlink"):
            self.assertEqual(guard._recheck(str(self.sys_temp / "vault-link"), resolved, str(self.checkout), False), "symlink")
        with patch("scripts.smoke_vault_guard.os.path.realpath", side_effect=OSError("boom")):
            with self.subTest(case="recheck_oserror"):
                self.assertEqual(guard._recheck(str(sub), resolved, str(self.checkout), False), "symlink")
        with patch("scripts.smoke_vault_guard.os.path.realpath", return_value=str(self.pointer_vault)):
            with self.subTest(case="recheck_moved"):
                self.assertEqual(guard._recheck(str(sub), resolved, str(self.checkout), True), "symlink")
        with patch("scripts.smoke_vault_guard._temp_roots", return_value=[]):
            with self.subTest(case="recheck_temp"):
                self.assertEqual(guard._recheck(str(sub), resolved, str(self.checkout), True), "not_temp")


if __name__ == "__main__":
    unittest.main()
