"""The fingerprint job may change only the pull-request macOS runner label."""

from __future__ import annotations

import importlib.util
import subprocess
import unittest
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "ci_pr_macos_runner",
    Path(__file__).resolve().parents[1] / ".github" / "ci_pr_macos_runner.py",
)
_MOD = importlib.util.module_from_spec(_SPEC)
assert _SPEC.loader is not None
_SPEC.loader.exec_module(_MOD)
_CHECK_NEW = _MOD._CHECK_NEW
_CHECK_OLD = _MOD._CHECK_OLD
_RUNS_ON_NEW = _MOD._RUNS_ON_NEW
_RUNS_ON_OLD = _MOD._RUNS_ON_OLD
allowed_ci_yml = _MOD.allowed_ci_yml
ci_yml_delta_ok = _MOD.ci_yml_delta_ok

PIN = "f25db631d41e2df622a2c53b42a91b139866c6de"
ROOT = Path(__file__).resolve().parents[1]


def _pin_ci() -> bytes:
    return subprocess.check_output(["git", "show", f"{PIN}:.github/workflows/ci.yml"], cwd=ROOT)


class CiPrMacosRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pin = _pin_ci()
        self.allowed = allowed_ci_yml(self.pin)
        self.assertIsNotNone(self.allowed)
        assert self.allowed is not None
        self.worktree = (ROOT / ".github/workflows/ci.yml").read_bytes()

    def test_worktree_is_the_allowed_delta(self) -> None:
        self.assertEqual(self.worktree, self.allowed)
        self.assertTrue(ci_yml_delta_ok(self.pin, self.worktree))
        self.assertTrue(ci_yml_delta_ok(self.pin, self.pin))

    def test_pin_anchors_are_unique(self) -> None:
        self.assertEqual(self.pin.count(_RUNS_ON_OLD), 1)
        self.assertEqual(self.pin.count(_CHECK_OLD), 1)
        self.assertNotIn(_RUNS_ON_NEW, self.pin)
        assert self.allowed is not None
        self.assertEqual(self.allowed.count(_RUNS_ON_NEW), 1)
        self.assertEqual(self.allowed.count(_CHECK_NEW), 1)

    def test_other_runner_label_fails(self) -> None:
        assert self.allowed is not None
        tampered = self.allowed.replace(b"macos-15", b"macos-14", 1)
        self.assertFalse(ci_yml_delta_ok(self.pin, tampered))

    def test_dropping_the_restore_fails(self) -> None:
        assert self.allowed is not None
        tampered = self.allowed.replace(b'          cp "$pin_ci" .github/workflows/ci.yml\n', b"", 1)
        self.assertFalse(ci_yml_delta_ok(self.pin, tampered))

    def test_editing_another_job_fails(self) -> None:
        assert self.allowed is not None
        tampered = self.allowed.replace(b"runs-on: ubuntu-latest\n", b"runs-on: ubuntu-24.04\n", 1)
        self.assertNotEqual(tampered, self.allowed)
        self.assertFalse(ci_yml_delta_ok(self.pin, tampered))

    def test_unknown_pin_text_fails_closed(self) -> None:
        self.assertIsNone(allowed_ci_yml(b"name: CI\n"))
        self.assertTrue(ci_yml_delta_ok(b"name: CI\n", b"name: CI\n"))
        self.assertFalse(ci_yml_delta_ok(b"name: CI\n", b"name: CI\njobs: {}\n"))
        assert self.allowed is not None
        self.assertTrue(ci_yml_delta_ok(self.allowed, self.allowed))


if __name__ == "__main__":
    unittest.main()
