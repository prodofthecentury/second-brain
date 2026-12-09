"""Generated family for the two H-unmarked-and-equal-vault refusals.

Fake directories only. The family is built here, not copied from a sealed corpus.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.smoke_vault_guard import MARK_BYTES, MARK_NAME, refusal

ROOT = Path(__file__).resolve().parents[1]
GUARD_PATH = ROOT / "scripts" / "smoke_vault_guard.py"
EXPECTED_TESTS = 2


def _mark(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / MARK_NAME).write_bytes(MARK_BYTES)


def _spellings(base: Path, parent: Path, vault: Path, tag: str) -> list[tuple[str, str]]:
    link = base / f"link-{tag}"
    link.symlink_to(vault, target_is_directory=True)
    via = base / f"via-{tag}"
    via.symlink_to(parent, target_is_directory=True)
    return [
        ("exact", str(vault)),
        ("trailing", str(vault) + os.sep),
        ("dotted", str(parent / vault.name / ".." / vault.name)),
        ("symlink", str(link)),
        ("ancestor", str(via / vault.name)),
    ]


def generate_family(base: Path) -> list[tuple[str, str | None, str, str]]:
    """Return (label, expected reason or None, vault spelling, pointer)."""
    base.mkdir(parents=True)
    pointer_parent = base / "pointer-parent"
    pointer = pointer_parent / "vault"
    pointer.mkdir(parents=True)
    plain_parent = base / "plain-parent"
    plain = plain_parent / "vault"
    plain.mkdir(parents=True)
    cases: list[tuple[str, str | None, str, str]] = []
    for label, spelling in _spellings(base, plain_parent, plain, "plain"):
        cases.append((f"unmarked-{label}", "unmarked", spelling, str(pointer)))
    empty = base / "empty-mark"
    empty.mkdir()
    (empty / MARK_NAME).write_bytes(b"")
    cases.append(("unmarked-empty-file", "unmarked", str(empty), str(pointer)))
    target = base / "mark-bytes"
    target.write_bytes(MARK_BYTES)
    linked_mark = base / "linked-mark"
    linked_mark.mkdir()
    (linked_mark / MARK_NAME).symlink_to(target)
    cases.append(("unmarked-symlink-file", "unmarked", str(linked_mark), str(pointer)))
    _mark(pointer)
    for label, spelling in _spellings(base, pointer_parent, pointer, "pointer"):
        cases.append((f"equal-{label}", "equal-pointer", spelling, str(pointer)))
    sibling = pointer_parent / "sibling"
    _mark(sibling)
    cases.append(("neighbour-sibling", None, str(sibling), str(pointer)))
    prefix = pointer_parent / (pointer.name + "x")
    _mark(prefix)
    cases.append(("neighbour-prefix", None, str(prefix), str(pointer)))
    child = pointer / "child"
    _mark(child)
    cases.append(("neighbour-child", None, str(child), str(pointer)))
    return cases


def _rows(cases: list[tuple[str, str | None, str, str]]) -> list[tuple[str, str | None, str | None]]:
    rows = []
    for label, expected, vault, pointer in cases:
        got = refusal(vault, pointer)
        if got != expected:
            raise AssertionError(f"{label}: {got!r} != {expected!r}")
        rows.append((label, expected, got))
    return rows


class _BlockSympy:
    def find_spec(self, fullname, path, target=None):  # noqa: ANN001
        if fullname == "sympy" or fullname.startswith("sympy."):
            raise ModuleNotFoundError(fullname)
        return None


def _sympy_names(source: str) -> list[str]:
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found += [a.name for a in node.names if a.name.split(".")[0] == "sympy"]
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "sympy":
            found.append(node.module or "")
    return found


class UnmarkedAndEqualVaultTests(unittest.TestCase):
    def test_generated_family_in_both_sympy_modes(self) -> None:
        source = GUARD_PATH.read_text(encoding="utf-8")
        self.assertEqual(_sympy_names(source), [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            natural = _rows(generate_family(root / "natural"))
            self.assertGreaterEqual(len(natural), 15)
            self.assertIn(("equal-ancestor", "equal-pointer", "equal-pointer"), natural)
            self.assertIn(("neighbour-child", None, None), natural)
            self.assertIn(("neighbour-prefix", None, None), natural)
            blocker = _BlockSympy()
            sys.meta_path.insert(0, blocker)
            try:
                blocked = _rows(generate_family(root / "blocked"))
            finally:
                sys.meta_path.remove(blocker)
            self.assertEqual(natural, blocked)

    def test_two_refusal_mutants_die(self) -> None:
        text = GUARD_PATH.read_text(encoding="utf-8")
        tests = [line for line in Path(__file__).read_text(encoding="utf-8").splitlines() if line.startswith("    def test_")]
        self.assertEqual(len(tests), EXPECTED_TESTS)
        mutants = (
            ('return "unmarked"  # UNMARKED-VAULT', 'return None  # UNMARKED-VAULT', "unmarked"),
            ('return "equal-pointer"  # EQUAL-POINTER', 'return None  # EQUAL-POINTER', "equal-pointer"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pointer = root / "pointer"
            pointer.mkdir()
            _mark(pointer)
            plain = root / "plain"
            plain.mkdir()
            link = root / "link"
            link.symlink_to(pointer, target_is_directory=True)
            probes = {
                "unmarked": (str(plain), str(pointer), "unmarked"),
                "equal-pointer": (str(link), str(pointer), "equal-pointer"),
            }
            for old, new, key in mutants:
                self.assertEqual(text.count(old), 1, old)
                mutated = text.replace(old, new)
                vault, pointer_path, expected = probes[key]
                real = _probe(text, vault, pointer_path, expected)
                self.assertEqual(real.returncode, 0, real.stderr)
                killed = _probe(mutated, vault, pointer_path, expected)
                self.assertNotEqual(killed.returncode, 0, f"survivor {key}: {killed.stderr}")


def _probe(source: str, vault: str, pointer: str, expected: str) -> subprocess.CompletedProcess[str]:
    overlay = tempfile.TemporaryDirectory()
    try:
        scripts = Path(overlay.name) / "scripts"
        scripts.mkdir()
        (scripts / "__init__.py").write_text("", encoding="utf-8")
        (scripts / "smoke_vault_guard.py").write_text(source, encoding="utf-8")
        env = {
            "PYTHONDONTWRITEBYTECODE": "1",
            "OVERLAY": overlay.name,
            "VAULT": vault,
            "POINTER": pointer,
            "EXPECTED": expected,
            "PATH": os.environ.get("PATH", ""),
        }
        code = (
            "import os, sys\n"
            "sys.path.insert(0, os.environ['OVERLAY'])\n"
            "from scripts.smoke_vault_guard import refusal\n"
            "got = refusal(os.environ['VAULT'], os.environ['POINTER'])\n"
            "raise SystemExit(0 if got == os.environ['EXPECTED'] else 1)\n"
        )
        return subprocess.run([sys.executable, "-c", code], cwd=overlay.name, env=env, capture_output=True, text=True)
    finally:
        overlay.cleanup()


if __name__ == "__main__":
    unittest.main()
