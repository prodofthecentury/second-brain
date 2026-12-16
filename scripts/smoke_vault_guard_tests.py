"""Fail-first cases for an unmarked vault and a vault whose realpath is the pointer."""
from __future__ import annotations
import ast, os, resource, sys, tempfile, threading, unittest
from pathlib import Path
from scripts import smoke_vault_guard as guard
MARK_NAME, MARK_BYTES = guard.MARK_NAME, guard.MARK_BYTES
def _mark(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True); (path / MARK_NAME).write_bytes(MARK_BYTES)
class _BlockSympy:
    def find_spec(self, fullname, path, target=None):  # noqa: ANN001
        if fullname == "sympy" or fullname.startswith("sympy."):
            raise ModuleNotFoundError(fullname)
        return None
def _both(check) -> None:
    check()
    sys.meta_path.insert(0, blocker := _BlockSympy())
    try: check()
    finally: sys.meta_path.remove(blocker)
def _expect(vault, pointer, reason) -> None:
    got = guard.refusal(vault, pointer)
    if got != reason or (isinstance(got, str) and (os.sep in got or "\0" in got)):
        raise AssertionError(repr(got))
def _home(base: Path, name: str, pointer, reason) -> None:
    home = base / name
    home.mkdir(); _mark(home / "vault")
    old = os.environ.get("HOME"); os.environ["HOME"] = str(home)
    try:
        _expect("~/vault", pointer, reason)
    finally:
        os.environ.pop("HOME", None) if old is None else os.environ.__setitem__("HOME", old)
class UnmarkedAndEqualVaultTests(unittest.TestCase):
    def test_unmarked_vault_is_refused(self) -> None:
        source = Path(guard.__file__).read_text(encoding="utf-8")
        bad = [n for n in ast.walk(ast.parse(source)) if isinstance(n, (ast.Import, ast.ImportFrom)) and "sympy" in ast.dump(n)]
        self.assertEqual((bad, guard.MARK_NAME, guard.MARK_BYTES), ([], "disposable-copy.mark", b"disposable-copy\n"))
        def check() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                base, pointer = Path(tmp), Path(tmp) / "pointer"
                _mark(pointer)
                plain = base / "plain"; plain.mkdir(); os.environ["CI"] = "1"
                _expect(str(plain), str(pointer), "unmarked"); os.environ.pop("CI", None)
                bodies = (b"", b"other\n", MARK_BYTES + b"x", b" disposable-copy\n", b"disposable-copy\n ", b"disposable-copy \n", b"disposable copy\n", b"Disposable-copy\n", b"DISPOSABLE-COPY\n", MARK_BYTES + b"\n")
                for i, body in enumerate(bodies):
                    folder = base / f"m{i}"; folder.mkdir(); (folder / MARK_NAME).write_bytes(body)
                    _expect(str(folder), str(pointer), "unmarked")
                linked, target = base / "link-mark", base / "bytes"
                linked.mkdir(); target.write_bytes(MARK_BYTES); (linked / MARK_NAME).symlink_to(target)
                _expect(str(linked), str(pointer), "unmarked")
                real_open = os.open
                for kind in ("symlink", "dir", "fifo"):
                    sw = base / f"swap-{kind}"; sw.mkdir(); sm = sw / MARK_NAME; sm.write_bytes(b"nope\n"); held = []
                    def _swap_open(path, flags, *args, _sm=sm, _kind=kind, _held=held, **kwargs):
                        if os.fspath(path) == os.fspath(_sm) and _sm.is_file() and not _sm.is_symlink():
                            os.unlink(_sm)
                            if _kind == "symlink": os.symlink(target, _sm)
                            elif _kind == "dir": _sm.mkdir()
                            else: os.mkfifo(_sm); threading.Thread(target=lambda: _held.append(open(_sm, "wb")), daemon=True).start()
                        return real_open(path, flags, *args, **kwargs)
                    os.open = _swap_open; box: list = []
                    def _call(_sw=sw, _box=box):
                        try: _box.append(guard.refusal(str(_sw), str(pointer)))
                        except Exception as exc: _box.append(type(exc).__name__)
                    worker = threading.Thread(target=_call, daemon=True); worker.start(); worker.join(3.5); os.open = real_open
                    if worker.is_alive() or box != ["unmarked"]: raise AssertionError("hung" if worker.is_alive() else repr(box))
                folder = base / "dir-mark"; folder.mkdir(); (folder / MARK_NAME).mkdir()
                _expect(str(folder), str(pointer), "unmarked")
                missing = pointer / "missing"
                _expect(str(missing), str(pointer), "unmarked"); _expect(str(missing), str(missing), "unmarked")
                for name in ("RUNNER_TEMP", "sb-ci-vault"):
                    ci = base / name; ci.mkdir(); _expect(str(ci), str(pointer), "unmarked")
                _expect("bad\0vault", str(pointer), "equal-pointer"); _expect("bad\udcffvault", str(pointer), "unmarked")
                locked = base / "locked"; locked.mkdir(); os.chmod(locked, 0)
                try: _expect(str(locked), str(pointer), "unmarked")
                finally: os.chmod(locked, 0o700)
                fifo = base / "fifo"; fifo.mkdir(); os.mkfifo(fifo / MARK_NAME); box: list = []
                worker = threading.Thread(target=lambda: box.append(guard.refusal(str(fifo), str(pointer))), daemon=True)
                worker.start(); worker.join(0.4)
                if worker.is_alive() or box != ["unmarked"]:
                    raise AssertionError("hung" if worker.is_alive() else repr(box))
                old = os.getcwd(); os.chdir(pointer)
                try:
                    misses = []
                    for blank in ("", None, "   "):
                        try: _expect(blank, str(pointer), "unmarked")
                        except AssertionError as exc: misses.append((blank, str(exc)))
                    if misses: raise AssertionError(misses)
                finally: os.chdir(old)
        _both(check)
    def test_equal_realpath_and_neighbours(self) -> None:
        def check() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                base, pointer = Path(tmp), Path(tmp) / "pointer"
                _mark(pointer)
                _expect(str(pointer), str(pointer), "equal-pointer"); _expect(str(pointer) + os.sep, str(pointer) + os.sep, "equal-pointer")
                _expect(str(pointer / "missing" / ".."), str(pointer), "equal-pointer")
                link = base / "link"; link.symlink_to(pointer, target_is_directory=True)
                _expect(str(link), str(pointer), "equal-pointer")
                parent, via = base / "parent", base / "via"; parent.mkdir()
                via.symlink_to(parent, target_is_directory=True); moved = parent / "vault"; _mark(moved)
                _expect(str(via / "vault"), str(moved), "equal-pointer"); _expect(str(via / "vault" / ".." / "vault"), str(moved), "equal-pointer")
                loop = base / "loop"; loop.symlink_to(loop)
                _expect(str(loop), str(pointer), "equal-pointer")
                marked = base / "marked"; _mark(marked); _expect(str(marked), str(loop), "equal-pointer")
                _home(base, "home", "~/vault", "equal-pointer")
                sibling = base / "sibling"; _mark(sibling)
                _expect(str(sibling), str(pointer), None)
                _expect(" " + str(sibling), str(pointer), None); _expect(str(sibling) + " ", str(pointer), None)
                _expect(str(pointer), " " + str(pointer) + " ", "equal-pointer")
                prefix = base / (pointer.name + "x"); _mark(prefix); _expect(str(prefix), str(pointer), None)
                _mark(pointer / "child"); _expect(str(pointer / "child"), str(pointer), None)
                _expect(str(sibling), "", None); _expect(str(sibling), None, None); _expect(str(loop), "", "unmarked")
                none = base / "None"; _mark(none); cwd = os.getcwd(); os.chdir(base)
                try: _expect(None, str(pointer), "unmarked"); _expect(str(none), None, None)
                finally: os.chdir(cwd)
                notdir = base / "notdir"; notdir.write_text("x"); under = base / "under"; under.symlink_to(notdir / "child"); _expect(str(under), str(pointer), "equal-pointer")
                lock = base / "lock"; lock.mkdir(); _mark(lock / "in"); into = base / "into"; into.symlink_to(lock / "in"); os.chmod(lock, 0)
                try: _expect(str(into), str(pointer), "equal-pointer") if os.geteuid() != 0 else None
                finally: os.chmod(lock, 0o700)
                _home(base, "home2", str(pointer), None)
                limit = resource.getrlimit(resource.RLIMIT_NOFILE); resource.setrlimit(resource.RLIMIT_NOFILE, (64, limit[1]))
                try: [_expect(str(sibling), str(pointer), None) for _ in range(200)]
                finally: resource.setrlimit(resource.RLIMIT_NOFILE, limit)
        _both(check)
if __name__ == "__main__":
    unittest.main()
