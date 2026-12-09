# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Smoke vault guard tests (buildlog/cards/H-20261209-smoke-vault-guard-v2-update-b.md).

Every vault here is a fresh folder. "Real vault" stand-ins live in a throwaway
folder under the home directory (outside the temp root) that the test creates
and deletes; no test reads or writes an owner vault.

Set SB_SMOKE_GUARD_MUTATION=1 to skip the subprocess classes (mutation runs).
"""
from __future__ import annotations

import ast
import contextlib
import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import uuid
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MUTATION_MODE = os.environ.get("SB_SMOKE_GUARD_MUTATION") == "1"
GUARD_LINE = "SMOKE_VAULT_GUARD: vault "
REFUSED_LINE = "SMOKE_VAULT_GUARD: refused"


def _g():
    return importlib.import_module("scripts.smoke_vault_guard")


def _under(child: Path, root: Path) -> bool:
    c = os.path.normcase(os.path.realpath(child))
    r = os.path.normcase(os.path.realpath(root))
    return c != r and c.startswith(r.rstrip(os.sep) + os.sep)


def _snapshot(folder: Path) -> dict[str, bytes | None]:
    out: dict[str, bytes | None] = {}
    for dirpath, dirnames, filenames in os.walk(folder, followlinks=False):
        for name in dirnames:
            out[os.path.relpath(os.path.join(dirpath, name), folder)] = None
        for name in filenames:
            path = os.path.join(dirpath, name)
            out[os.path.relpath(path, folder)] = Path(path).read_bytes()
    return out


def _can_symlink(base: Path) -> bool:
    probe = base / f"symlink-probe-{uuid.uuid4().hex[:6]}"
    try:
        os.symlink(base, probe, target_is_directory=True)
    except (OSError, NotImplementedError):
        return False
    probe.unlink()
    return True


def _refused(fn, *args, **kwargs) -> SystemExit:
    try:
        fn(*args, **kwargs)
    except SystemExit as exc:
        return exc
    raise AssertionError(f"{getattr(fn, '__name__', fn)} did not refuse")


class _FakeArea(unittest.TestCase):
    """A private temp dir plus a throwaway 'real vault' stand-in outside temp."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="sb-guard-test-")
        self.tmp = Path(os.path.realpath(self._tmp.name))
        self.fake = Path.home() / f".sb-smoke-guard-fake-{uuid.uuid4().hex[:10]}"
        self.fake.mkdir(exist_ok=False)
        self.addCleanup(shutil.rmtree, self.fake, True)
        self.addCleanup(self._tmp.cleanup)
        if _under(self.fake, Path(tempfile.gettempdir())):
            self.skipTest("home directory is inside the temp root")
        self.my_vault = self.fake / "Documents" / "MyVault"
        (self.my_vault / "2-atoms").mkdir(parents=True)
        (self.my_vault / "0-raw").mkdir()
        (self.my_vault / "2-atoms" / "owner.md").write_text("owner atom\n", encoding="utf-8")
        (self.my_vault / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
        self.before = _snapshot(self.my_vault)

    def assertVaultUntouched(self) -> None:
        self.assertFalse((self.my_vault / ".sidecar").exists(), "smoke wrote .sidecar into the fake real vault")
        self.assertEqual(_snapshot(self.my_vault), self.before)

    def child_env(self, **overrides: str) -> dict[str, str]:
        env = dict(os.environ)
        env.pop("BRAIN_VAULT_DIR", None)
        state = self.tmp / "empty-state"
        state.mkdir(exist_ok=True)
        env["BRAIN_SECURITY_STATE_DIR"] = str(state)
        env["XDG_STATE_HOME"] = str(self.tmp / "xdg-state")
        env["XDG_DATA_HOME"] = str(self.tmp / "xdg-data")
        env["PYTHONIOENCODING"] = "utf-8"
        env.update(overrides)
        return env

    def run_child(self, args: list[str], env: dict[str, str], timeout: int = 600) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, *args], cwd=str(ROOT), env=env, capture_output=True,
            text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False,
        )

    def import_probe(self, env: dict[str, str]) -> tuple[subprocess.CompletedProcess, dict[str, str]]:
        code = (
            "import os, scripts.smoke_test, scripts.config as c\n"
            "print('BRAIN_DIR=' + c.BRAIN_DIR)\n"
            "print('ENV=' + os.environ.get('BRAIN_VAULT_DIR', ''))\n"
        )
        done = self.run_child(["-c", code], env, timeout=300)
        values = dict(line.split("=", 1) for line in done.stdout.splitlines() if "=" in line)
        return done, values


@unittest.skipIf(MUTATION_MODE, "subprocess class skipped in mutation mode")
class SmokeRunRefusalTests(_FakeArea):
    def test_f1_env_redirect_command_exits_2_and_writes_nothing(self) -> None:
        env = self.child_env(
            BRAIN_SECURITY_STATE_DIR=str(self.tmp / "empty"),
            TMPDIR=str(self.fake / "Documents"),
            BRAIN_VAULT_DIR=str(self.my_vault),
        )
        done = self.run_child([str(ROOT / "scripts" / "smoke_test.py")], env)
        self.assertEqual(done.returncode, 2, done.stdout[-400:] + done.stderr[-400:])
        self.assertIn(REFUSED_LINE, done.stderr)
        self.assertVaultUntouched()

    def test_plain_run_with_non_temp_vault_writes_nothing(self) -> None:
        env = self.child_env(BRAIN_VAULT_DIR=str(self.my_vault))
        done = self.run_child([str(ROOT / "scripts" / "smoke_test.py")], env)
        self.assertEqual(done.returncode, 2, done.stdout[-400:] + done.stderr[-400:])
        self.assertVaultUntouched()

    def test_f3_tmpdir_parent_of_named_vault_is_refused(self) -> None:
        home_tmp = self.fake / "tmp"
        brain = home_tmp / "brain"
        brain.mkdir(parents=True)
        (brain / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
        env = self.child_env(TMPDIR=str(home_tmp), BRAIN_VAULT_DIR=str(brain))
        done = self.run_child([str(ROOT / "scripts" / "smoke_test.py")], env)
        self.assertEqual(done.returncode, 2, done.stderr[-400:])
        self.assertEqual(sorted(p.name for p in brain.iterdir()), [".sb-vault-copy"])

    def test_f3_temp_root_inside_vault_layout_is_refused(self) -> None:
        env = self.child_env(TMPDIR=str(self.my_vault))
        done = self.run_child([str(ROOT / "scripts" / "smoke_test.py")], env)
        self.assertEqual(done.returncode, 2, done.stderr[-400:])
        self.assertIn(REFUSED_LINE, done.stderr)
        self.assertVaultUntouched()

    def test_f3_existing_marked_dir_under_temp_root_is_refused(self) -> None:
        existing = self.tmp / "sb-smoke-vault-existing"
        existing.mkdir()
        (existing / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
        env = self.child_env(TMPDIR=str(self.tmp), BRAIN_VAULT_DIR=str(existing))
        done = self.run_child([str(ROOT / "scripts" / "smoke_test.py")], env)
        self.assertEqual(done.returncode, 2, done.stderr[-400:])
        self.assertEqual(sorted(p.name for p in existing.iterdir()), [".sb-vault-copy"])

    def test_import_order_config_first_is_refused(self) -> None:
        env = self.child_env(TMPDIR=str(self.tmp))
        done = self.run_child(["-c", "import scripts.config\nimport scripts.smoke_test\n"], env, timeout=300)
        self.assertEqual(done.returncode, 2, done.stderr[-400:])
        self.assertIn(REFUSED_LINE, done.stderr)

    def test_must_not_fire_default_run_uses_fresh_temp_vault(self) -> None:
        private_tmp = self.tmp / "private-tmp"
        private_tmp.mkdir()
        done = self.run_child([str(ROOT / "scripts" / "smoke_test.py")], self.child_env(TMPDIR=str(private_tmp)))
        self.assertEqual(done.returncode, 0, done.stdout[-800:] + done.stderr[-800:])
        self.assertIn("SMOKE_TEST_OK", done.stdout)
        used = [line[len(GUARD_LINE):].strip() for line in done.stderr.splitlines() if line.startswith(GUARD_LINE)]
        self.assertEqual(len(used), 1, done.stderr[-400:])
        vault = Path(used[0])
        self.assertEqual(vault.parent, private_tmp)
        self.assertTrue(vault.name.startswith("sb-smoke-vault-"))
        if os.name != "nt":
            self.assertEqual([p for p in private_tmp.iterdir() if p.name.startswith("sb-smoke-vault-")], [])
        self.assertVaultUntouched()


@unittest.skipIf(MUTATION_MODE, "subprocess class skipped in mutation mode")
class PointerAndPinImportTests(_FakeArea):
    def _pointer_case(self, kind: str) -> None:
        state = self.tmp / f"state-{kind}"
        state.mkdir()
        pointer = state / "vault-path.txt"
        if kind == "symlink":
            real = self.tmp / "real-pointer.txt"
            real.write_text(str(self.my_vault) + "\n", encoding="utf-8")
            try:
                os.symlink(real, pointer)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
        elif kind == "two_lines":
            pointer.write_text(f"{self.my_vault}\n{self.my_vault}\n", encoding="utf-8")
        else:
            pointer.write_text(str(self.my_vault) + "\n", encoding="utf-8")
        if kind == "chmod000":
            if os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0):
                self.skipTest("chmod 000 is not enforced here")
            pointer.chmod(0)
            self.addCleanup(pointer.chmod, 0o600)
        private_tmp = self.tmp / f"tmp-{kind}"
        private_tmp.mkdir()
        done, values = self.import_probe(self.child_env(BRAIN_SECURITY_STATE_DIR=str(state), TMPDIR=str(private_tmp)))
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        brain = Path(values.get("BRAIN_DIR", ""))
        self.assertEqual(brain.parent, private_tmp, f"{kind}: BRAIN_DIR={brain}")
        self.assertTrue(brain.name.startswith("sb-smoke-vault-"))
        self.assertVaultUntouched()

    def test_f2_valid_pointer_is_not_used(self) -> None:
        self._pointer_case("valid")

    def test_f2_symlinked_pointer_is_not_used(self) -> None:
        self._pointer_case("symlink")

    def test_f2_two_line_pointer_is_not_used(self) -> None:
        self._pointer_case("two_lines")

    def test_f2_unreadable_pointer_is_not_used(self) -> None:
        self._pointer_case("chmod000")

    def test_f4_env_and_config_hold_the_realpath(self) -> None:
        real_tmp = self.tmp / "real-tmp"
        real_tmp.mkdir()
        link_tmp = self.tmp / "link-tmp"
        try:
            os.symlink(real_tmp, link_tmp, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        done, values = self.import_probe(self.child_env(TMPDIR=str(link_tmp)))
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        self.assertEqual(values.get("ENV"), values.get("BRAIN_DIR"))
        brain = values.get("BRAIN_DIR", "")
        self.assertEqual(brain, os.path.realpath(brain))
        self.assertEqual(Path(brain).parent, real_tmp)


class SmokeTestImportOrderTests(unittest.TestCase):
    def test_guard_is_first_import_and_first_call(self) -> None:
        tree = ast.parse((ROOT / "scripts" / "smoke_test.py").read_text(encoding="utf-8"))
        body = [
            node for node in tree.body
            if not (isinstance(node, ast.If) or (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)))
        ]
        first, second = body[0], body[1]
        self.assertIsInstance(first, ast.ImportFrom)
        self.assertEqual(first.module, "scripts.smoke_vault_guard")
        self.assertIsInstance(second, ast.Assign)
        self.assertIsInstance(second.value, ast.Call)
        self.assertEqual(getattr(second.value.func, "id", None), "guard_smoke_vault")


class PathKeyTests(unittest.TestCase):
    def test_f5_extended_prefix_keys_equal_plain(self) -> None:
        g = _g()
        self.assertEqual(g.path_key(r"\\?\C:\Users\me\Documents", nt=True), g.path_key(r"C:\Users\me\Documents", nt=True))
        self.assertEqual(g.path_key(r"\\?\UNC\srv\share\x", nt=True), g.path_key(r"\\srv\share\x", nt=True))
        self.assertEqual(g.path_key(r"\\?\unc\srv\share\x", nt=True), g.path_key(r"\\srv\share\x", nt=True))
        self.assertEqual(g.path_key("C:/Users/me/Documents/", nt=True), g.path_key(r"c:\users\ME\documents", nt=True))
        self.assertFalse(g.is_strictly_under(r"\\?\C:\Users\me\Documents\Vault", r"C:\Users\me\AppData\Local\Temp", nt=True))
        self.assertTrue(g.is_strictly_under(r"\\?\C:\T\sb-smoke-vault-1", r"C:\T", nt=True))

    def test_f3_case_kept_distinct_on_posix_folded_on_windows(self) -> None:
        g = _g()
        self.assertNotEqual(g.path_key("/h/Tmp/brain", nt=False), g.path_key("/h/tmp/brain", nt=False))
        self.assertFalse(g.is_strictly_under("/h/Tmp/brain", "/h/tmp", nt=False))
        self.assertTrue(g.is_strictly_under(r"C:\h\Tmp\brain", r"c:\h\tmp", nt=True))
        self.assertEqual(g.path_key(r"\\?\C:\X", nt=False), r"\\?\C:\X")

    def test_strictly_under_edges(self) -> None:
        g = _g()
        self.assertFalse(g.is_strictly_under("/t", "/t", nt=False))
        self.assertFalse(g.is_strictly_under("/t2/v", "/t", nt=False))
        self.assertFalse(g.is_strictly_under("/", "/t", nt=False))
        self.assertTrue(g.is_strictly_under("/t/a/b", "/t/", nt=False))
        self.assertTrue(g.is_strictly_under("/t/../t/v", "/t", nt=False))
        self.assertFalse(g.is_strictly_under("/t/v/..", "/t", nt=False))
        self.assertTrue(g.is_strictly_under("/v", "/", nt=False))

    def test_default_mode_follows_the_platform(self) -> None:
        g = _g()
        nt = os.name == "nt"
        self.assertEqual(g.path_key("X/Y"), g.path_key("X/Y", nt=nt))
        self.assertEqual(g.is_strictly_under("/h/Tmp/b", "/h/tmp"), nt)
        if not nt:
            self.assertEqual(g.canonical("\\\\?\\x"), os.path.realpath("\\\\?\\x"))


class GuardInProcessTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="sb-guard-unit-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(os.path.realpath(self._tmp.name))
        self.root = self.base / "root"
        self.root.mkdir()

    def guard(self, environ: dict | None = None, modules: dict | None = None, root: Path | None = None):
        return _g().guard_smoke_vault(
            environ={} if environ is None else environ,
            modules={} if modules is None else modules,
            temp_root=str(root or self.root),
            register_cleanup=False,
        )

    def test_fresh_vault_is_pinned_and_exported(self) -> None:
        env: dict = {}
        pin = self.guard(environ=env)
        self.assertEqual(Path(pin.path).parent, self.root)
        self.assertTrue(Path(pin.path).name.startswith("sb-smoke-vault-"))
        self.assertEqual(env["BRAIN_VAULT_DIR"], pin.path)
        st = os.lstat(pin.path)
        self.assertEqual((pin.dev, pin.ino), (st.st_dev, st.st_ino))
        self.assertEqual(os.listdir(pin.path), [])
        _g().verify_pinned(pin)
        _g().verify_config(pin, pin.path)
        _g().cleanup(pin)
        self.assertFalse(os.path.exists(pin.path))

    def test_external_vault_dir_is_refused(self) -> None:
        exc = _refused(self.guard, environ={"BRAIN_VAULT_DIR": str(self.root / "sb-smoke-vault-x")})
        self.assertEqual(exc.code, 2)
        self.assertEqual(os.listdir(self.root), [])

    def test_blank_external_vault_dir_counts_as_unset(self) -> None:
        env = {"BRAIN_VAULT_DIR": "  "}
        pin = self.guard(environ=env)
        self.assertEqual(env["BRAIN_VAULT_DIR"], pin.path)

    def test_vault_modules_loaded_first_are_refused(self) -> None:
        for name in ("scripts.config", "scripts.rebuild_vectors"):
            exc = _refused(self.guard, modules={"scripts": object(), name: object()})
            self.assertEqual(exc.code, 2)
        self.assertEqual(os.listdir(self.root), [])
        pin = self.guard(modules={"scripts": object(), "scripts.smoke_test": object(), "scripts.smoke_vault_guard": object()})
        self.assertTrue(os.path.isdir(pin.path))

    def test_non_temp_path_with_marker_is_refused(self) -> None:
        outside = self.base / "outside" / "vault"
        outside.mkdir(parents=True)
        (outside / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
        exc = _refused(_g().check_vault_path, str(outside), str(self.root))
        self.assertEqual(exc.code, 2)

    def test_filesystem_root_temp_root_is_refused(self) -> None:
        anchor = os.path.abspath(os.sep)
        _refused(_g().check_temp_root, anchor)

    def test_missing_temp_root_is_refused(self) -> None:
        _refused(_g().check_temp_root, str(self.base / "missing"))

    def test_verify_config_refuses_symlinked_or_other_brain_dir(self) -> None:
        pin = self.guard()
        _refused(_g().verify_config, pin, str(self.root))
        if not _can_symlink(self.base):
            self.skipTest("symlinks unavailable")
        link = self.base / "vault-link"
        os.symlink(pin.path, link, target_is_directory=True)
        exc = _refused(_g().verify_config, pin, str(link))
        self.assertEqual(getattr(exc, "reason", None), "config-brain-dir-mismatch")

    def test_swap_vault_for_symlink_is_refused(self) -> None:
        if not _can_symlink(self.base):
            self.skipTest("symlinks unavailable")
        pin = self.guard()
        decoy = self.base / "outside-vault"
        decoy.mkdir()
        os.rename(pin.path, str(self.base / "moved-vault"))
        os.symlink(decoy, pin.path, target_is_directory=True)
        exc = _refused(_g().verify_pinned, pin)
        self.assertEqual(getattr(exc, "reason", None), "pin-mismatch")
        _refused(_g().cleanup, pin)
        self.assertTrue(decoy.is_dir())

    def test_parent_rename_swap_is_refused(self) -> None:
        pin = self.guard()
        name = Path(pin.path).name
        os.rename(self.root, self.base / "root-moved")
        (self.root / name).mkdir(parents=True)
        (self.root / name / "owner.md").write_text("look-alike\n", encoding="utf-8")
        exc = _refused(_g().verify_pinned, pin)
        self.assertEqual(getattr(exc, "reason", None), "pin-mismatch")
        _refused(_g().cleanup, pin)
        self.assertTrue((self.root / name / "owner.md").is_file())

    def test_parent_symlink_swap_is_refused(self) -> None:
        if not _can_symlink(self.base):
            self.skipTest("symlinks unavailable")
        pin = self.guard()
        name = Path(pin.path).name
        lookalike = self.base / "lookalike"
        (lookalike / name).mkdir(parents=True)
        os.rename(self.root, self.base / "root-moved")
        os.symlink(lookalike, self.root, target_is_directory=True)
        exc = _refused(_g().verify_pinned, pin)
        self.assertEqual(getattr(exc, "reason", None), "pin-mismatch")

    def test_root_symlinked_to_its_moved_self_is_refused(self) -> None:
        if not _can_symlink(self.base):
            self.skipTest("symlinks unavailable")
        pin = self.guard()
        moved = self.base / "root-moved"
        os.rename(self.root, moved)
        os.symlink(moved, self.root, target_is_directory=True)
        exc = _refused(_g().verify_pinned, pin)
        self.assertEqual(getattr(exc, "reason", None), "pin-mismatch")

    def test_pin_naming_a_regular_file_is_refused(self) -> None:
        target = self.root / "file"
        target.write_text("x\n", encoding="utf-8")
        st = os.lstat(target)
        pin = _g().PinnedVault(str(target), st.st_dev, st.st_ino)
        _refused(_g().verify_pinned, pin)

    def test_cleanup_is_registered_only_when_asked(self) -> None:
        from unittest import mock

        g = _g()
        with mock.patch.object(g.atexit, "register") as register:
            pin = g.guard_smoke_vault(environ={}, modules={}, temp_root=str(self.root), register_cleanup=True)
            register.assert_called_once_with(g._cleanup_at_exit, pin)
            self.guard()
            register.assert_called_once()

    def test_cleanup_at_exit_swallows_refusal_and_keeps_decoy(self) -> None:
        pin = self.guard()
        os.rename(pin.path, str(self.base / "moved-vault"))
        Path(pin.path).mkdir()
        (Path(pin.path) / "keep.md").write_text("x\n", encoding="utf-8")
        _g()._cleanup_at_exit(pin)
        self.assertTrue((Path(pin.path) / "keep.md").is_file())

    def test_vault_removed_is_refused(self) -> None:
        pin = self.guard()
        os.rmdir(pin.path)
        _refused(_g().verify_pinned, pin)


@dataclass(frozen=True)
class _FamilyCase:
    relation: str
    must_refuse: bool
    root: Path
    candidate: Path | None


def generate_smoke_vault_family(base: Path, *, tokens: int = 3) -> list[_FamilyCase]:
    cases: list[_FamilyCase] = []
    for index in range(tokens):
        tok = f"{index}{uuid.uuid4().hex[:4]}"
        root = base / f"tmp{tok}"
        root.mkdir(parents=True)
        outside = base / f"outside-{tok}" / "vault"
        outside.mkdir(parents=True)
        (outside / ".sb-vault-copy").write_text("marker\n", encoding="utf-8")
        cases.append(_FamilyCase("outside_marked", True, root, outside))
        cases.append(_FamilyCase("temp_root_itself", True, root, root))
        sibling = base / f"tmp{tok}2" / "v"
        sibling.mkdir(parents=True)
        cases.append(_FamilyCase("root_prefix_sibling", True, root, sibling))
        if _can_symlink(base):
            link = root / f"link-{tok}"
            os.symlink(outside, link, target_is_directory=True)
            cases.append(_FamilyCase("symlink_to_outside", True, root, link))
        layout_root = base / f"layout-{tok}"
        (layout_root / ("2-atoms" if index % 2 == 0 else "0-raw")).mkdir(parents=True)
        cases.append(_FamilyCase("layout_in_root", True, layout_root, None))
        anc = base / f"anc-{tok}"
        (anc / ("0-raw" if index % 2 == 0 else "2-atoms")).mkdir(parents=True)
        deep_root = anc / "sub" / "tmp"
        deep_root.mkdir(parents=True)
        cases.append(_FamilyCase("layout_in_ancestor", True, deep_root, None))
        cases.append(_FamilyCase("fresh_child", False, root, None))
        nested = root / f"a-{tok}" / "b"
        nested.mkdir(parents=True)
        cases.append(_FamilyCase("nested_child", False, root, nested))
        stem = root / f"sb-smoke-vault-{tok}"
        stem.mkdir()
        neighbour = root / f"sb-smoke-vault-{tok}-copy"
        neighbour.mkdir()
        cases.append(_FamilyCase("name_prefix_neighbour", False, root, neighbour))
        lookalike_root = base / f"lookalike-{tok}"
        (lookalike_root / "2-atoms-old").mkdir(parents=True)
        (lookalike_root / "0-raw.md").write_text("not a folder\n", encoding="utf-8")
        cases.append(_FamilyCase("layout_lookalike", False, lookalike_root, None))
    return cases


def _run_family_case(case: _FamilyCase) -> str:
    """Return 'refused' or 'allowed'. Never inspects refusal message keywords."""
    g = _g()
    try:
        if case.candidate is None:
            pin = g.guard_smoke_vault(environ={}, modules={}, temp_root=str(case.root), register_cleanup=False)
            if Path(pin.path).parent != Path(os.path.realpath(case.root)):
                raise AssertionError(f"{case.relation}: vault not a direct child of the root")
            g.cleanup(pin)
        else:
            g.check_vault_path(str(case.candidate), str(case.root))
    except SystemExit as exc:
        if exc.code != 2:
            raise AssertionError(f"{case.relation}: exit code {exc.code}")
        return "refused"
    return "allowed"


@contextlib.contextmanager
def _sympy_blocked():
    """Force-off SymPy mode (PP-09): import raises, then restore."""
    import builtins

    real = builtins.__import__
    saved = {k: sys.modules.pop(k) for k in list(sys.modules) if k == "sympy" or k.startswith("sympy.")}

    def blocked(name, *args, **kwargs):  # noqa: ANN001
        if name == "sympy" or name.startswith("sympy."):
            raise ImportError("sympy blocked for family mode")
        return real(name, *args, **kwargs)

    builtins.__import__ = blocked
    try:
        yield
    finally:
        builtins.__import__ = real
        sys.modules.update(saved)


class SmokeVaultFamilyTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="sb-guard-family-")
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(os.path.realpath(self._tmp.name))

    def _summarise(self, cases: list[_FamilyCase]) -> list[tuple[str, bool, str]]:
        rows = []
        for case in cases:
            outcome = _run_family_case(case)
            self.assertEqual(outcome, "refused" if case.must_refuse else "allowed", f"{case.relation} {case.candidate}")
            rows.append((case.relation, case.must_refuse, outcome))
        return rows

    def test_generated_family_must_fire_and_must_not_fire(self) -> None:
        cases = generate_smoke_vault_family(self.base / "natural")
        self.assertGreaterEqual(len(cases), 24)
        must_fire = {c.relation for c in cases if c.must_refuse}
        must_not = {c.relation for c in cases if not c.must_refuse}
        expected_fire = {"outside_marked", "temp_root_itself", "root_prefix_sibling", "layout_in_root", "layout_in_ancestor"}
        if _can_symlink(self.base):
            expected_fire.add("symlink_to_outside")
        self.assertEqual(must_fire, expected_fire)
        self.assertEqual(must_not, {"fresh_child", "nested_child", "name_prefix_neighbour", "layout_lookalike"})
        natural = self._summarise(cases)
        with _sympy_blocked():
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401
            blocked = self._summarise(generate_smoke_vault_family(self.base / "blocked"))
        self.assertEqual(natural, blocked)


if __name__ == "__main__":
    unittest.main()
