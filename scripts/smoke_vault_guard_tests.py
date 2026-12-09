"""Fail-first cases for an unmarked vault and a vault whose realpath is the pointer."""
from __future__ import annotations
import ast, sys, tempfile, unittest
from pathlib import Path
from scripts import smoke_vault_guard as guard

MARK_NAME, MARK_BYTES = guard.MARK_NAME, guard.MARK_BYTES

def _mark(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    (path / MARK_NAME).write_bytes(MARK_BYTES)

class _BlockSympy:
    def find_spec(self, fullname, path, target=None):  # noqa: ANN001
        if fullname == "sympy" or fullname.startswith("sympy."):
            raise ModuleNotFoundError(fullname)
        return None

def _both(check) -> None:
    check()
    blocker = _BlockSympy()
    sys.meta_path.insert(0, blocker)
    try:
        check()
    finally:
        sys.meta_path.remove(blocker)

def _world():
    tmp = tempfile.TemporaryDirectory()
    base = Path(tmp.name)
    pointer = base / "pointer"
    _mark(pointer)
    return tmp, base, pointer

def _expect(vault, pointer, reason) -> None:
    got = guard.refusal(vault, pointer)
    if got != reason:
        raise AssertionError(f"{got!r} != {reason!r}")

class UnmarkedAndEqualVaultTests(unittest.TestCase):
    def test_unmarked_vault_is_refused(self) -> None:
        source = Path(guard.__file__).read_text(encoding="utf-8")
        bad = [ast.dump(n) for n in ast.walk(ast.parse(source)) if isinstance(n, (ast.Import, ast.ImportFrom)) and "sympy" in ast.dump(n)]
        self.assertEqual(bad, [])
        def check() -> None:
            tmp, base, pointer = _world()
            try:
                plain = base / "plain"
                plain.mkdir()
                _expect(str(plain), str(pointer), "unmarked")
                empty = base / "empty-mark"
                empty.mkdir()
                (empty / MARK_NAME).write_bytes(b"")
                _expect(str(empty), str(pointer), "unmarked")
                linked = base / "link-mark"
                linked.mkdir()
                target = base / "bytes"
                target.write_bytes(MARK_BYTES)
                (linked / MARK_NAME).symlink_to(target)
                _expect(str(linked), str(pointer), "unmarked")
                folder = base / "dir-mark"
                folder.mkdir()
                (folder / MARK_NAME).mkdir()
                _expect(str(folder), str(pointer), "unmarked")
                _expect(str(pointer / "missing"), str(pointer), "unmarked")
                _expect("", str(pointer), "unmarked")
                _expect(None, str(pointer), "unmarked")
            finally:
                tmp.cleanup()
        _both(check)

    def test_equal_realpath_is_refused(self) -> None:
        def check() -> None:
            tmp, base, pointer = _world()
            try:
                _expect(str(pointer), str(pointer), "equal-pointer")
                link = base / "link"
                link.symlink_to(pointer, target_is_directory=True)
                _expect(str(link), str(pointer), "equal-pointer")
                parent = base / "parent"
                parent.mkdir()
                via = base / "via"
                via.symlink_to(parent, target_is_directory=True)
                moved = parent / "vault"
                _mark(moved)
                _expect(str(via / "vault"), str(moved), "equal-pointer")
                _expect(str(via / "vault" / ".." / "vault"), str(moved), "equal-pointer")
                loop = base / "loop"
                loop.symlink_to(loop)
                _expect(str(loop), str(pointer), "equal-pointer")
            finally:
                tmp.cleanup()
        _both(check)

    def test_marked_neighbour_is_not_these_rules(self) -> None:
        def check() -> None:
            tmp, base, pointer = _world()
            try:
                sibling = base / "sibling"
                _mark(sibling)
                _expect(str(sibling), str(pointer), None)
                prefix = base / (pointer.name + "x")
                _mark(prefix)
                _expect(str(prefix), str(pointer), None)
                child = pointer / "child"
                _mark(child)
                _expect(str(child), str(pointer), None)
                _expect(str(sibling), "", None)
                _expect(str(sibling), None, None)
                loop = base / "loop"
                loop.symlink_to(loop)
                _expect(str(loop), "", "unmarked")
            finally:
                tmp.cleanup()
        _both(check)

if __name__ == "__main__":
    unittest.main()
