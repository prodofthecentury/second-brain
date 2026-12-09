#!/usr/bin/env python3
"""Plain-default smoke_test refusal. unittest only. Fake world under /tmp.

Does not import scripts.config or scripts.smoke_test until HOME,
XDG_STATE_HOME and BRAIN_SECURITY_STATE_DIR are directories under /tmp.
Runs scripts/smoke_test.py only in that same fake world.
"""

from __future__ import annotations

import builtins
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[1]
_TMP = Path("/tmp").resolve()


def _under_tmp(path: Path) -> bool:
    raw = Path(path)
    if not str(raw).startswith("/tmp/"):
        return False
    resolved = raw.resolve()
    return resolved == _TMP or _TMP in resolved.parents


def _require_fake_world(home: Path, xdg: Path, security: Path, pointer: Path) -> None:
    """Print the three env values and the pointer, then refuse outside /tmp."""
    print(f"HOME={home}", flush=True)
    print(f"XDG_STATE_HOME={xdg}", flush=True)
    print(f"BRAIN_SECURITY_STATE_DIR={security}", flush=True)
    print(f"POINTER={pointer}", flush=True)
    for label, path in (
        ("HOME", home),
        ("XDG_STATE_HOME", xdg),
        ("BRAIN_SECURITY_STATE_DIR", security),
        ("POINTER", pointer),
    ):
        if not _under_tmp(path):
            raise SystemExit(f"refuse: {label}={path} is outside /tmp")


def _make_fake_world(prefix: str) -> tuple[Path, Path, Path, Path, Path]:
    root = Path(tempfile.mkdtemp(prefix=prefix, dir="/tmp"))
    home = root / "home"
    xdg = root / "xdg"
    security = root / "security"
    vault = root / "pointer-vault"
    for path in (home, xdg, security, vault):
        path.mkdir(parents=True)
    (security / "vault-path.txt").write_text(str(vault) + "\n", encoding="utf-8")
    _require_fake_world(home, xdg, security, vault)
    return root, home, xdg, security, vault


def _arm_process_env(home: Path, xdg: Path, security: Path) -> None:
    """Point this process at the fake world. Does not unset the three."""
    os.environ["HOME"] = str(home)
    os.environ["XDG_STATE_HOME"] = str(xdg)
    os.environ["BRAIN_SECURITY_STATE_DIR"] = str(security)


def _child_env(home: Path, xdg: Path, security: Path, *, vault_dir: str | None) -> dict[str, str]:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(home),
        "XDG_STATE_HOME": str(xdg),
        "BRAIN_SECURITY_STATE_DIR": str(security),
        "PYTHONDONTWRITEBYTECODE": "1",
        "LANG": os.environ.get("LANG", "C.UTF-8"),
    }
    if vault_dir is not None:
        env["BRAIN_VAULT_DIR"] = vault_dir
    return env


def _artifact_hits(root: Path) -> list[str]:
    hits: list[str] = []
    if not root.exists():
        return hits
    for dirpath, dirnames, filenames in os.walk(root):
        for name in list(dirnames) + list(filenames):
            if name in {".sidecar", "vector-rebuild.lock", "embed-cache"} or name.startswith(
                "embed-cache"
            ):
                hits.append(str(Path(dirpath) / name))
    return hits


class _SympyBlocked:
    def __enter__(self):
        self._real = builtins.__import__
        self._saved = {
            key: sys.modules.pop(key)
            for key in list(sys.modules)
            if key == "sympy" or key.startswith("sympy.")
        }

        def blocked(name, *args, **kwargs):
            if name == "sympy" or name.startswith("sympy."):
                raise ImportError("sympy blocked for family mode")
            return self._real(name, *args, **kwargs)

        builtins.__import__ = blocked
        return self

    def __exit__(self, *exc):
        builtins.__import__ = self._real
        sys.modules.update(self._saved)
        return False


def _generate_family(base: Path, *, seed: int = 20261209) -> list[tuple[str, str | None, bool]]:
    """Must-fire spellings of 'no env', and disposable must-not-fire dirs.

    Names come from a seeded RNG. The relation label is for the report only.
    """
    rng = random.Random(seed)
    cases: list[tuple[str, str | None, bool]] = [
        ("unset", None, True),
        ("empty", "", True),
        ("whitespace", " \t", True),
    ]
    pointer_name = "pointer-vault"
    for index in range(3):
        token = f"t{rng.randrange(10**6):06d}"
        area = base / f"area-{token}"
        disposable = area / f"disp-{token}"
        prefix_neighbour = area / f"{pointer_name}-copy"
        unrelated = base / f"other-{token}" / "copy"
        for relation, path in (
            (f"disposable_{index}", disposable),
            (f"prefix_neighbour_{index}", prefix_neighbour),
            (f"unrelated_{index}", unrelated),
        ):
            path.mkdir(parents=True, exist_ok=True)
            if path.name == pointer_name or path.name == ".sidecar":
                raise AssertionError("generated neighbour collided with the pointer vault")
            cases.append((relation, str(path), False))
    return cases


class PlainDefaultSmokeRefusalTests(unittest.TestCase):
    """The script itself, in a fake world, on a plain default run."""

    def test_plain_default_refuses_before_pointer_vault_writes(self) -> None:
        _root, home, xdg, security, vault = _make_fake_world("sb-smoke-default-fire-")
        _arm_process_env(home, xdg, security)
        env = _child_env(home, xdg, security, vault_dir=None)
        self.assertNotIn("BRAIN_VAULT_DIR", env)
        before = _artifact_hits(vault) + _artifact_hits(security)
        self.assertEqual(before, [])
        completed = subprocess.run(
            [sys.executable, str(REPO / "scripts" / "smoke_test.py")],
            cwd=str(REPO),
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        hits = _artifact_hits(vault) + _artifact_hits(security)
        self.assertEqual(
            completed.returncode,
            2,
            f"stdout={completed.stdout!r} stderr={completed.stderr!r} hits={hits}",
        )
        self.assertEqual(hits, [], hits)
        self.assertIn("VAULT_GUARD: refused plain-default-no-env", completed.stderr)

    def test_disposable_vault_dir_is_not_refused_at_entry(self) -> None:
        """Must-not-fire neighbour: BRAIN_VAULT_DIR set to a disposable dir."""
        _root, home, xdg, security, vault = _make_fake_world("sb-smoke-default-neighbour-")
        _arm_process_env(home, xdg, security)
        disposable = _root / "disposable-vault"
        disposable.mkdir()
        self.assertNotEqual(disposable.resolve(), vault.resolve())
        env = _child_env(home, xdg, security, vault_dir=str(disposable))
        proc = subprocess.Popen(
            [sys.executable, str(REPO / "scripts" / "smoke_test.py")],
            cwd=str(REPO),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            try:
                _out, err = proc.communicate(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                _out, err = proc.communicate()
                err = err or ""
            else:
                err = err or ""
                self.assertNotEqual(proc.returncode, 2, err)
            self.assertNotIn("VAULT_GUARD: refused plain-default-no-env", err)
            self.assertEqual(_artifact_hits(vault), [])
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()


class PlainDefaultFamilyTests(unittest.TestCase):
    """Generated family for the entry predicate. Both SymPy modes."""

    def setUp(self) -> None:
        self._root, self._home, self._xdg, self._security, self._vault = _make_fake_world(
            "sb-smoke-default-family-"
        )
        _arm_process_env(self._home, self._xdg, self._security)

    def _predicate(self):
        from scripts.smoke_test import plain_default_would_write_pointer_vault

        return plain_default_would_write_pointer_vault

    def _summarise(self, cases) -> list[tuple[str, bool, bool]]:
        predicate = self._predicate()
        rows = []
        for relation, vault_dir, must_refuse in cases:
            env = {"BRAIN_VAULT_DIR": vault_dir} if vault_dir is not None else {}
            refused = predicate(env)
            self.assertEqual(refused, must_refuse, relation)
            if vault_dir:
                self.assertNotEqual(Path(vault_dir).name, self._vault.name)
            rows.append((relation, must_refuse, refused))
        return rows

    def test_generated_family_both_sympy_modes(self) -> None:
        natural_cases = _generate_family(self._root / "natural")
        must_fire = {relation for relation, _value, refuse in natural_cases if refuse}
        must_not = {relation for relation, _value, refuse in natural_cases if not refuse}
        self.assertEqual(must_fire, {"unset", "empty", "whitespace"})
        self.assertTrue(any(relation.startswith("prefix_neighbour_") for relation in must_not))
        self.assertTrue(any(relation.startswith("disposable_") for relation in must_not))
        self.assertTrue(any(relation.startswith("unrelated_") for relation in must_not))
        natural = self._summarise(natural_cases)
        with _SympyBlocked():
            with self.assertRaises(ImportError):
                import sympy  # noqa: F401
            blocked = self._summarise(_generate_family(self._root / "blocked"))
        self.assertEqual(
            [(relation, must, refused) for relation, must, refused in natural],
            [(relation, must, refused) for relation, must, refused in blocked],
        )
        self.assertEqual(
            [row[1:] for row in natural],
            [row[1:] for row in blocked],
        )


if __name__ == "__main__":
    unittest.main()
