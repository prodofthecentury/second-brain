"""Refuse an unmarked vault, and a vault that resolves to the pointer vault."""
from __future__ import annotations
import os, stat
from pathlib import Path
MARK_NAME = "disposable-copy.mark"
MARK_BYTES = b"disposable-copy\n"
def _resolved(path: str) -> Path:
    try:
        if not str(path).strip():
            raise ValueError("blank")
        expanded = Path(path).expanduser()
        os.stat(expanded)
    except FileNotFoundError:
        return expanded.resolve()
    except ValueError:
        raise RuntimeError("unresolved")
    return expanded.resolve()
def same_dir(left: str, right: str) -> bool:
    try:
        left_real = _resolved(left)
        right_real = _resolved(right)
    except (OSError, RuntimeError):
        return True
    try:
        return os.path.samefile(left_real, right_real)
    except OSError:
        return False
def is_marked(path: str) -> bool:
    try:
        mark = _resolved(path) / MARK_NAME
        info = os.lstat(mark)
        if not stat.S_ISREG(info.st_mode):
            return False
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(os.fspath(mark), flags)
    except (OSError, RuntimeError):
        return False
    try: data = os.read(fd, len(MARK_BYTES) + 1)
    except OSError: data = b""
    finally: os.close(fd)
    return data == MARK_BYTES
def refusal(vault_dir: str | None, pointer_dir: str | None) -> str | None:
    vault = str(vault_dir or "").strip()
    pointer = str(pointer_dir or "").strip()
    if vault and pointer and same_dir(vault, pointer):
        return "equal-pointer"
    if not is_marked(vault):
        return "unmarked"
    return None
