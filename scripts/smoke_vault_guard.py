"""Refuse an unmarked vault, and a vault that resolves to the pointer vault.

DE-18: both paths are resolved before they are compared. This module does not
pin a temp directory and does not allow a directory because of its name.
It reads a marker. It does not write one, and it is not installed into smoke_test.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

MARK_NAME = "disposable-copy.mark"
MARK_BYTES = b"disposable-copy\n"


def _resolved(path: str) -> Path:
    return Path(path).expanduser().resolve()


def resolves_to_same_dir(left: str, right: str) -> bool:
    """True when both paths resolve to one directory, including via a symlink."""
    try:
        a = _resolved(left)
        b = _resolved(right)
    except (OSError, RuntimeError):
        return True
    if a == b:
        return True
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def directory_is_marked(path: str) -> bool:
    """True only for a regular marker file with the exact bytes, not a symlink."""
    try:
        mark = _resolved(path) / MARK_NAME
        if mark.is_symlink():
            return False
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(os.fspath(mark), flags)
    except (OSError, RuntimeError):
        return False
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            return False
        data = os.read(fd, len(MARK_BYTES) + 1)
    finally:
        os.close(fd)
    return data == MARK_BYTES


def refusal(vault_dir: str | None, pointer_dir: str | None) -> str | None:
    """Return 'unmarked' or 'equal-pointer', or None when these two rules do not fire.

    The reason contains no path. A resolve failure fails closed.
    """
    vault = str(vault_dir or "").strip()
    pointer = str(pointer_dir or "").strip()
    same = False
    if vault and pointer:
        same = resolves_to_same_dir(vault, pointer)
    elif pointer and not vault:
        same = True
    if same:
        return "equal-pointer"  # EQUAL-POINTER
    marked = bool(vault) and directory_is_marked(vault)
    if not marked:
        return "unmarked"  # UNMARKED-VAULT
    return None
