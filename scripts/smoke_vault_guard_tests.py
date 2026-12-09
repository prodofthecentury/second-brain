"""Family tests for scripts/smoke_vault_guard.py (must-refuse + must-not-fire)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.smoke_vault_guard import (  # noqa: E402
    accepted_temp_roots,
    default_installed_vault_dirs,
    enforce_smoke_vault_guard,
    path_contains,
    path_key,
    same_path,
    vault_refusal,
)


class SmokeVaultGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="sb-smoke-guard-")
        self.base = Path(self._tmp.name)
        self.sys_temp = self.base / "sys-temp"
        self.home = self.base / "home"
        self.good = self.sys_temp / "copy"
        # Live vault stays outside the mocked temp root so accepted_temp_roots
        # is not rejected as containing the live vault.
        self.live_parent = self.base / "state"
        self.live = self.live_parent / "live-vault"
        self.checkout = self.base / "checkout"
        for path in (self.good, self.live, self.home, self.checkout):
            path.mkdir(parents=True)
        self.state = self.base / "security"
        self.state.mkdir()
        (self.state / "vault-path.txt").write_text(str(self.live.resolve()) + "\n", encoding="utf-8")
        self.xdg = self.base / "xdg-data"
        self.local = self.base / "local-app"
        self._env = mock.patch.dict(
            os.environ,
            {
                "BRAIN_SECURITY_STATE_DIR": str(self.state),
                "BRAIN_VAULT_DIR": str(self.good),
                "HOME": str(self.home),
                "USERPROFILE": str(self.home),
                "XDG_DATA_HOME": str(self.xdg),
                "XDG_STATE_HOME": str(self.base / "xdg-state"),
                "LOCALAPPDATA": str(self.local),
                "RUNNER_TEMP": "",
                "TMPDIR": "",
                "TEMP": "",
                "TMP": "",
            },
            clear=False,
        )
        self._env.start()
        self._temp = mock.patch(
            "scripts.smoke_vault_guard.tempfile_gettempdir",
            return_value=str(self.sys_temp),
        )
        self._temp.start()

    def tearDown(self) -> None:
        self._temp.stop()
        self._env.stop()
        self._tmp.cleanup()

    def _code(self, brain: str | None, repo: Path | None = None) -> str | None:
        if brain is None:
            os.environ.pop("BRAIN_VAULT_DIR", None)
        else:
            os.environ["BRAIN_VAULT_DIR"] = brain
        return vault_refusal(repo or self.checkout)

    def test_generated_family_must_refuse_and_must_not_fire(self) -> None:
        sibling = self.sys_temp / "copy-sibling"
        sibling.mkdir()
        inside_live = self.live / "nested"
        inside_live.mkdir()
        outside = self.base / "outside-temp" / "x"
        outside.mkdir(parents=True)

        must_refuse = [
            (None, "unset"),
            ("", "unset"),
            (str(self.live), "equals_live_vault"),
            (str(inside_live), "inside_live_vault"),
            (str(self.live_parent), "contains_live_vault"),
            (str(self.sys_temp), "not_temp"),
            (str(outside), "not_temp"),
        ]
        for brain, expect in must_refuse:
            self.assertEqual(self._code(brain), expect, repr(brain))

        os.environ["BRAIN_VAULT_DIR"] = "   "
        self.assertEqual(vault_refusal(self.checkout), "unset")

        dotted = self.sys_temp / "copy" / "." / ".." / "copy"
        must_allow = [
            str(self.good),
            str(sibling),
            str(self.good) + os.sep,
            str(dotted),
        ]
        for brain in must_allow:
            self.assertIsNone(self._code(brain), brain)

        # Prefix neighbour of the live name must not fire as containment.
        live_named = self.sys_temp / (self.live.name + "-copy")
        live_named.mkdir()
        self.assertIsNone(self._code(str(live_named)))
        self.assertFalse(path_contains(self.live, live_named))
        self.assertFalse(same_path(self.live, live_named))

    def test_runner_temp_root_allows_ci_shaped_copy(self) -> None:
        runner = self.base / "runner-temp"
        copy = runner / "sb-ci-vault"
        copy.mkdir(parents=True)
        os.environ["RUNNER_TEMP"] = str(runner)
        self.tempdir = self._temp
        # gettempdir still mocked to sys_temp; runner is an extra accepted root.
        self.assertTrue(any(same_path(r, runner) for r in accepted_temp_roots(self.checkout)))
        self.assertIsNone(self._code(str(copy)))
        # Root `/` must never be accepted.
        os.environ["RUNNER_TEMP"] = "/"
        self.assertFalse(any(same_path(r, Path("/")) for r in accepted_temp_roots(self.checkout)))
        os.environ["RUNNER_TEMP"] = str(runner)
        # A temp root that is home is rejected.
        os.environ["TMPDIR"] = str(self.home)
        roots = accepted_temp_roots(self.checkout)
        self.assertFalse(any(same_path(r, self.home) for r in roots))

        # GHA shape: RUNNER_TEMP lives under $HOME (must-not-fire neighbour).
        under_home = self.home / "work" / "_temp"
        ci_copy = under_home / "sb-ci-vault"
        ci_copy.mkdir(parents=True)
        os.environ["RUNNER_TEMP"] = str(under_home)
        os.environ.pop("TMPDIR", None)
        self.assertTrue(any(same_path(r, under_home) for r in accepted_temp_roots(self.checkout)))
        self.assertIsNone(self._code(str(ci_copy)))

    def test_symlinked_ancestor_live_vault_refused_sibling_allowed(self) -> None:
        real_root = self.base / "real-root"
        live = real_root / "second-brain" / "brain"
        live.mkdir(parents=True)
        (self.state / "vault-path.txt").write_text(str(live.resolve()) + "\n", encoding="utf-8")
        link_root = self.base / "link-root"
        copy_link = self.sys_temp / "copy-link"
        try:
            link_root.symlink_to(real_root, target_is_directory=True)
            copy_link.symlink_to(live, target_is_directory=True)
        except OSError as exc:
            if sys.platform.startswith("linux"):
                raise
            self.skipTest(f"symlink creation not permitted: {exc}")

        via_link = link_root / "second-brain" / "brain"
        self.assertEqual(path_key(via_link), path_key(live))
        self.assertEqual(self._code(str(copy_link)), "equals_live_vault")
        # Symlinked ancestor resolves to the live vault on both sides (DE-18).
        self.assertEqual(self._code(str(via_link)), "equals_live_vault")
        sibling = self.sys_temp / "sibling-copy"
        sibling.mkdir()
        self.assertIsNone(self._code(str(sibling)))

    def test_repo_brain_under_temp_refused(self) -> None:
        temp_checkout = self.sys_temp / "repo"
        (temp_checkout / "brain").mkdir(parents=True)
        self.assertEqual(self._code(str(temp_checkout / "brain"), repo=temp_checkout), "equals_live_vault")

    def test_installed_default_under_temp_refused(self) -> None:
        # Platform default: XDG under mocked temp (Linux), LOCALAPPDATA (Windows),
        # or ~/Library/... (Darwin). Create that path and require live refusal.
        if sys.platform != "darwin" and os.name != "nt":
            os.environ["XDG_DATA_HOME"] = str(self.sys_temp)
        target = default_installed_vault_dirs()[0]
        target.mkdir(parents=True, exist_ok=True)
        self.assertEqual(self._code(str(target)), "equals_live_vault")

    def test_enforce_exits_before_config_import(self) -> None:
        with mock.patch("sys.stdout") as out:
            enforce_smoke_vault_guard()
        out.write.assert_not_called()
        os.environ.pop("BRAIN_VAULT_DIR", None)
        with self.assertRaises(SystemExit) as ctx:
            enforce_smoke_vault_guard()
        self.assertEqual(ctx.exception.code, 2)

        env = os.environ.copy()
        env.pop("BRAIN_VAULT_DIR", None)
        env["BRAIN_SECURITY_STATE_DIR"] = str(self.state)
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import runpy, sys\n"
                    "try:\n"
                    "    runpy.run_path('scripts/smoke_test.py', run_name='notmain')\n"
                    "except SystemExit:\n"
                    "    pass\n"
                    "print('CONFIG', 'scripts.config' in sys.modules)\n"
                ),
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertIn("CONFIG False", proc.stdout)
        self.assertNotIn(str(self.live), proc.stdout + proc.stderr)

    def test_both_sympy_modes(self) -> None:
        self.assertIsNone(self._code(str(self.good)))
        with _sympy_blocked():
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401
            self.assertEqual(self._code(None), "unset")
            self.assertIsNone(self._code(str(self.good)))


@contextmanager
def _sympy_blocked():
    import builtins

    real = builtins.__import__
    saved = {k: sys.modules.pop(k) for k in list(sys.modules) if k == "sympy" or k.startswith("sympy.")}

    def blocked(name, *args, **kwargs):  # noqa: ANN001
        if name == "sympy" or name.startswith("sympy."):
            raise ImportError("sympy blocked")
        return real(name, *args, **kwargs)

    builtins.__import__ = blocked
    try:
        yield
    finally:
        builtins.__import__ = real
        sys.modules.update(saved)


if __name__ == "__main__":
    unittest.main()
