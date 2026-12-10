"""Family tests for the superseded archive. Temporary vault copies only."""
from __future__ import annotations
import ast, hashlib, sys, tempfile, unittest, zipfile
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
import scripts.superseded_archive as sa
DATASET = "a8d928ee9f6097966ce68075151055377da878294ec53dc904c83328da0ae415"
def _cases():
    rows = []
    for i in range(8):
        token = hashlib.sha256(f"20261211:{i}".encode()).hexdigest()[:8]
        keep, drop, near = [f"{a}{token} {b} {i}\n".encode() for a, b in (("K", "current"), ("D", "outdated"), ("D", "current"))]
        rows.append((keep + drop + near, len(keep), len(keep) + len(drop), keep, drop, near, f"notes/{i}.md", f"later-{i}"))
    return rows
class _Block:
    def find_spec(self, fullname, path, target=None):
        if fullname == "sympy" or fullname.startswith("sympy."): raise ImportError("sympy forced off")
        return None
@contextmanager
def _mode(name: str):
    blocker = _Block()
    if name == "off": sys.meta_path.insert(0, blocker)
    try:
        if name not in ("natural", "off"): raise AssertionError(name)
        yield
    finally:
        if blocker in sys.meta_path: sys.meta_path.remove(blocker)
@contextmanager
def _tmp():
    with tempfile.TemporaryDirectory() as name: yield Path(name)
def _no(test, fn) -> None:
    with test.assertRaises(sa.ArchiveError): fn()

class SupersededArchiveTests(unittest.TestCase):

    def test_line_cap_dataset_and_no_delete_api(self) -> None:
        names = ("superseded_archive.py", "superseded_archive_tests.py")
        total = sum(len((ROOT / "scripts" / name).read_text(encoding="utf-8").splitlines()) for name in names)
        self.assertLessEqual(total, 300)
        blob = b"".join(row[0] for row in _cases())
        self.assertEqual((hashlib.sha256(blob).hexdigest(), len(blob)), (DATASET, 488))
        public = [name for name in dir(sa) if not name.startswith("_")]
        self.assertFalse(any(name in public for name in ("delete", "remove", "purge", "discard", "unlink", "rmtree")))
        src = Path(sa.__file__).read_text(encoding="utf-8")
        self.assertNotIn("os.remove", src)
        self.assertFalse(any(word in src.lower() for word in ("cosine", "sympy", "embed")))
        defs = [node.name for node in ast.walk(ast.parse(src)) if isinstance(node, ast.FunctionDef)]
        self.assertFalse(any(name.startswith(("delete", "remove", "purge")) for name in defs))

    def _family(self, mode: str):
        with _mode(mode), _tmp() as root:
            (root / "notes").mkdir(); summary = []
            for body, start, end, keep, drop, near, rel, by in _cases():
                (root / rel).write_bytes(body)
                row = sa.archive_fact(root, rel, start, end, by, owner_approved=True, moved_on="2026-12-11")
                left, restored = (root / rel).read_bytes(), sa.restore_bytes(root, row["original_hash"])
                self.assertEqual((left, restored, row["original_hash"]), (keep + near, drop, hashlib.sha256(drop).hexdigest()))
                self.assertFalse(sa.search(root, drop.decode().strip()))
                self.assertTrue(any(hit["layer"] == "main" for hit in sa.search(root, keep.decode().strip())))
                hist = sa.search(root, drop.decode().strip(), include_history=True)
                self.assertTrue(any(hit["layer"] == "history" and hit["original_hash"] == row["original_hash"] for hit in hist))
                summary.append((row["original_hash"], left, row["path"], row["date_moved"], row["superseded_by"]))
            self.assertTrue(all(item["date_moved"] == "2026-12-11" and set(sa._FIELDS) <= item.keys() for item in sa.browse(root)))
            with patch.object(sa, "ZipFile", side_effect=AssertionError("zip opened")): self.assertEqual(len(sa.browse(root)), 8)
            with zipfile.ZipFile(root / sa.ARCHIVE_DIR / "items.zip") as zf:
                self.assertTrue(all(i.compress_type == zipfile.ZIP_DEFLATED and i.filename.endswith(".bin") and "/" not in i.filename for i in zf.infolist()))
            return tuple(summary)

    def test_family_in_both_sympy_modes(self) -> None:
        self.assertEqual(self._family("natural"), self._family("off"))

    def test_approval_span_escape_and_cafe_bytes(self) -> None:
        body, start, end = _cases()[0][:3]
        for flag in (False, None, "yes", 1):
            with _tmp() as root:
                (root / "n.md").write_bytes(body)
                _no(self, lambda: sa.archive_fact(root, "n.md", start, end, "later", owner_approved=flag, moved_on="2026-12-11"))
                self.assertEqual((root / "n.md").read_bytes(), body); self.assertFalse((root / sa.ARCHIVE_DIR).exists())
        with _tmp() as root:
            (root / "n.md").write_bytes(b"abcdef"); (root / "link.md").symlink_to(root / "n.md")
            for pair in ((-1, 2), (0, 0), (4, 2), (0, 99), (True, 3), ("0", 2)):
                _no(self, lambda pair=pair: sa.archive_fact(root, "n.md", pair[0], pair[1], "later", owner_approved=True, moved_on="2026-12-11"))
            refused = (("../n.md", "later", "2026-12-11"), (sa.ARCHIVE_DIR + "/x.md", "later", "2026-12-11"), ("link.md", "later", "2026-12-11"), ("n.md", "  ", "2026-12-11"), ("n.md", "later", "11-12-2026"))
            for rel, by, day in refused:
                _no(self, lambda rel=rel, by=by, day=day: sa.archive_fact(root, rel, 0, 1, by, owner_approved=True, moved_on=day))
            self.assertEqual((root / "n.md").read_bytes(), b"abcdef"); self.assertFalse((root / sa.ARCHIVE_DIR).exists())
            raw = "café fact\n".encode(); (root / "u.md").write_bytes(raw)
            row = sa.archive_fact(root, "u.md", 0, raw.index(b" "), "later", owner_approved=True, moved_on="2026-12-11")
            self.assertEqual((sa.restore_bytes(root, row["original_hash"]), (root / "u.md").read_bytes()), ("café".encode(), b" fact\n"))

    def test_history_failure_and_live_pointer(self) -> None:
        with _tmp() as root:
            (root / "old.md").write_bytes(b"OLD-FACT\n"); (root / "now.md").write_bytes(b"NOW-FACT\n")
            row = sa.archive_note_version(root, "old.md", "now.md", owner_approved=True, moved_on="2026-12-11")
            self.assertFalse((root / "old.md").exists())
            self.assertEqual(((root / "now.md").read_bytes(), sa.restore_bytes(root, row["original_hash"])), (b"NOW-FACT\n", b"OLD-FACT\n"))
            opened: list[int] = []
            real = sa.ZipFile
            with patch.object(sa, "ZipFile", lambda *a, **k: opened.append(1) or real(*a, **k)):
                self.assertEqual((sa.search(root, "history"), sa.search(root, "OLD-FACT")), ([], []))
            self.assertEqual(opened, [])
            self.assertEqual(sa.search(root, "NOW-FACT")[0]["layer"], "main")
            self.assertEqual(sa.search(root, "OLD-FACT", include_history=True)[0]["layer"], "history")
            _no(self, lambda: sa.search(root, "OLD-FACT", include_history="yes"))
            paths = [root / "now.md", root / sa.ARCHIVE_DIR / "items.zip"]
            self.assertEqual(sa.filter_retrieval_paths(root, paths), [paths[0]])
            self.assertEqual(len(sa.filter_retrieval_paths(root, paths, include_history=True)), 2)
            _no(self, lambda: sa.filter_retrieval_paths(root, paths, include_history="history"))
            listed, digest = sa.browse(root)[0], hashlib.sha256(b"OLD-FACT\n").hexdigest()
            self.assertEqual((listed["path"], listed["superseded_by"], listed["date_moved"], listed["original_hash"]), ("old.md", "now.md", "2026-12-11", digest))
        with _tmp() as root:
            (root / "n.md").write_bytes(b"KEEP\nDROP\n")
            with patch("scripts.superseded_archive.os.replace", side_effect=OSError("full")):
                _no(self, lambda: sa.archive_fact(root, "n.md", 5, 9, "later", owner_approved=True, moved_on="2026-12-11"))
            self.assertEqual((root / "n.md").read_bytes(), b"KEEP\nDROP\n")
            self.assertEqual(sa.restore_bytes(root, sa.browse(root)[0]["original_hash"]), b"DROP")
        with _tmp() as base:
            vault = base / "vault"; vault.mkdir(); (vault / "n.md").write_bytes(b"abc-def")
            (base / "vault-path.txt").write_text(str(vault.resolve()) + "\n", encoding="utf-8")
            with patch.object(sa, "_pointer", lambda: base / "vault-path.txt"):
                for folder, rel in ((vault, "n.md"), (base, "vault/n.md")):
                    _no(self, lambda folder=folder, rel=rel: sa.archive_fact(folder, rel, 0, 3, "later", owner_approved=True, moved_on="2026-12-11"))
            self.assertEqual((vault / "n.md").read_bytes(), b"abc-def")
            self.assertFalse((vault / sa.ARCHIVE_DIR).exists() or (base / sa.ARCHIVE_DIR).exists())
if __name__ == "__main__": unittest.main()
