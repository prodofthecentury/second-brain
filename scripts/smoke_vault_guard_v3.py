# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Refuse smoke_test before it can write into a pointer vault.

This module does not import scripts.config at import time. The plain-default
refusal exits before any pointer read. Fake worlds only: callers override
every env var that can name a vault.
"""

from __future__ import annotations

import os
import stat
import sys
import tempfile
import unicodedata
from pathlib import Path

# Stable line. No path, no username. Script entry and main() both use it.
_VAULT_GUARD_STDERR = "VAULT_GUARD: refused\n"

# U+034F COMBINING GRAPHEME JOINER is category Mn, so a Cf/whitespace strip
# leaves it in place. It is ignored for the sentinel check, same as None.
_SENTINEL_IGNORABLE = "\u034f"
_SENTINEL_RESIDUES = frozenset({"none", "null"})
# Blank TMPDIR names. These are not whitespace: U+115F and U+3164 and
# U+FFA0 are Lo, and U+2800 is So.
_TEMP_BLANK_CHARS = frozenset({"\u034f", "\u115f", "\u2800", "\u3164", "\uffa0"})
_TEMP_BLANK_RESIDUES = frozenset({"none", "null", "nil", "undefined"})


def brain_vault_dir_refused(raw: str | None) -> bool:
    """Unset, blank, or a none/null sentinel.

    Residue drops Unicode whitespace, category Cf, and U+034F. Empty residue
    refuses. Residue that casefolds to none or null refuses. nil is not a
    vault-dir sentinel; it is a temp-dir name.
    """
    if raw is None:
        return True
    residue = "".join(
        ch
        for ch in raw
        if not (ch.isspace() or unicodedata.category(ch) == "Cf" or ch == _SENTINEL_IGNORABLE)
    )
    if residue == "":
        return True
    return residue.casefold() in _SENTINEL_RESIDUES


def _refuse_vault_guard() -> None:
    sys.stderr.write(_VAULT_GUARD_STDERR)
    sys.stderr.flush()
    raise SystemExit(2)


def refuse_plain_default_vault_dir() -> None:
    """Exit 2 when BRAIN_VAULT_DIR is unset, blank, or a none/null sentinel."""
    if brain_vault_dir_refused(os.environ.get("BRAIN_VAULT_DIR")):
        _refuse_vault_guard()


def temp_name_is_blank_token(raw: str) -> bool:
    """True for a TMPDIR/TEMP/TMP value that is a blank or sentinel name.

    Whitespace, category Cf, U+034F, U+115F, U+2800, U+3164, U+FFA0, and the
    residues none, null, nil, and undefined. These are relative directory
    names, not an unset variable. undefined is not a BRAIN_VAULT_DIR sentinel.
    """
    residue = "".join(
        ch
        for ch in raw
        if not (ch.isspace() or unicodedata.category(ch) == "Cf" or ch in _TEMP_BLANK_CHARS)
    )
    if residue == "":
        return True
    return residue.casefold() in _TEMP_BLANK_RESIDUES


def _same_dir(left: Path, right: Path) -> bool:
    """True when both paths are one directory, including a case-only spelling."""
    if left == right:
        return True
    try:
        if os.path.samefile(left, right):
            return True
    except OSError:
        pass
    try:
        left_stat = left.stat()
        right_stat = right.stat()
    except OSError:
        return False
    if left_stat.st_ino == 0 or right_stat.st_ino == 0:
        return False
    return (left_stat.st_dev, left_stat.st_ino) == (right_stat.st_dev, right_stat.st_ino)


def realpath_inside(path: Path, root: Path) -> bool:
    """True when path resolves equal to root or as a descendant of root.

    A spelling that sits outside the vault and a symlink that resolves inside
    are inside. A case-only spelling of the same directory is inside.
    A symlink loop refuses. Comparison is on resolved paths.
    """
    try:
        path_r = path.expanduser().resolve()
        root_r = root.expanduser().resolve()
    except RuntimeError:
        _refuse_vault_guard()
    except OSError:
        return False
    if path_r == root_r or _same_dir(path_r, root_r):
        return True
    try:
        path_r.relative_to(root_r)
        return True
    except ValueError:
        return False


# A disposable fixture vault carries this regular file. The mark is a property
# of that directory. It is not an environment variable and not a directory name.
# There is no RUNNER_TEMP, CI, or GITHUB_ACTIONS exemption.
DISPOSABLE_MARK_NAME = "disposable-copy.mark"
DISPOSABLE_MARK_BYTES = b"disposable-copy\n"


def mark_disposable_vault(vault: str | Path) -> None:
    """Write the disposable-copy mark into a fixture vault. A symlink is not used."""
    root = Path(vault)
    root.mkdir(parents=True, exist_ok=True)
    target = root / DISPOSABLE_MARK_NAME
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(target, flags | nofollow, 0o644)
    try:
        os.write(fd, DISPOSABLE_MARK_BYTES)
    finally:
        os.close(fd)


def vault_has_disposable_mark(vault: Path) -> bool:
    """True only for a regular mark file inside this vault directory."""
    try:
        root = vault.expanduser().resolve()
    except (OSError, RuntimeError):
        return False
    mark = root / DISPOSABLE_MARK_NAME
    try:
        info = os.lstat(mark)
    except OSError:
        return False
    if not stat.S_ISREG(info.st_mode):
        return False
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(mark, flags)
    except OSError:
        return False
    try:
        data = os.read(fd, len(DISPOSABLE_MARK_BYTES) + 8)
    finally:
        os.close(fd)
    return data == DISPOSABLE_MARK_BYTES


def temp_path_is_inside_vault(temp: Path, vault: Path) -> bool:
    """True when realpath(temp) is the vault or a directory inside it.

    A temp directory that only contains the vault is not inside it.
    A symlink loop refuses. A case-only spelling of the same directory is inside.
    """
    try:
        temp_r = temp.expanduser().resolve()
        vault_r = vault.expanduser().resolve()
    except RuntimeError:
        _refuse_vault_guard()
    except OSError:
        return False
    if temp_r == vault_r or _same_dir(temp_r, vault_r):
        return True
    try:
        temp_r.relative_to(vault_r)
        return True
    except ValueError:
        return False


def temp_path_overlaps_pointer(temp: Path, pointer: Path) -> bool:
    """True when realpath(temp) is the pointer vault, inside it, or contains it.

    Both sides are resolved (symlinks and dotted paths) before compare.
    A scratch directory that is not the vault, not inside it, and not an
    ancestor of it does not overlap. A symlink loop refuses.
    """
    try:
        temp_r = temp.expanduser().resolve()
        pointer_r = pointer.expanduser().resolve()
    except RuntimeError:
        _refuse_vault_guard()
    except OSError:
        return False
    if temp_r == pointer_r or _same_dir(temp_r, pointer_r):
        return True
    # INSIDE-POINTER: a subdirectory such as notes overlaps.
    try:
        temp_r.relative_to(pointer_r)
        return True
    except ValueError:
        pass
    try:
        pointer_r.relative_to(temp_r)
        return True
    except ValueError:
        return False


def _localappdata_pointer_file() -> Path | None:
    """Windows LOCALAPPDATA pointer, including the AppData\\Local fallback.

    LOCALAPPDATA-POINTER: deleting this function's lookup must fail the
    LOCALAPPDATA test. The owner runs Windows.
    """
    local = (os.environ.get("LOCALAPPDATA") or "").strip()
    if local:
        return Path(local).expanduser() / "SecondBrain" / "security" / "vault-path.txt"
    if os.name == "nt":
        home = (os.environ.get("HOME") or os.environ.get("USERPROFILE") or "").strip()
        if home:
            return (
                Path(home).expanduser()
                / "AppData"
                / "Local"
                / "SecondBrain"
                / "security"
                / "vault-path.txt"
            )
    return None


def _appdata_pointer_file() -> Path | None:
    """Roaming APPDATA pointer. Distinct from LOCALAPPDATA."""
    appdata = (os.environ.get("APPDATA") or "").strip()
    if not appdata:
        return None
    return Path(appdata).expanduser() / "SecondBrain" / "security" / "vault-path.txt"


def _home_pointer_files() -> list[Path]:
    """Pointer files under HOME and, when HOME is unset, USERPROFILE."""
    files: list[Path] = []
    seen: set[str] = set()
    for key in ("HOME", "USERPROFILE"):
        raw = (os.environ.get(key) or "").strip()
        if not raw or raw in seen:
            continue
        seen.add(raw)
        files.append(
            Path(raw).expanduser() / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt"
        )
    return files


def _xdg_pointer_file() -> Path | None:
    xdg = (os.environ.get("XDG_STATE_HOME") or "").strip()
    if not xdg:
        return None
    return Path(xdg).expanduser() / "SecondBrain" / "security" / "vault-path.txt"


def _security_override_pointer_file() -> Path | None:
    # SECURITY-OVERRIDE-POINTER: a redirected custom dir still counts.
    override = (os.environ.get("BRAIN_SECURITY_STATE_DIR") or "").strip()
    if not override:
        return None
    return Path(override).expanduser() / "vault-path.txt"


def _default_pointer_files() -> list[Path]:
    """Pointer files that stay visible when the security dir is redirected.

    BRAIN_SECURITY_STATE_DIR can name an isolated directory. The pointer can
    still sit under XDG_STATE_HOME, HOME, USERPROFILE, LOCALAPPDATA, or APPDATA.
    """
    files: list[Path] = []
    xdg = _xdg_pointer_file()
    if xdg is not None:
        files.append(xdg)
    files.extend(_home_pointer_files())
    local = _localappdata_pointer_file()
    if local is not None:
        files.append(local)
    appdata = _appdata_pointer_file()
    if appdata is not None:
        files.append(appdata)
    return files


def _candidate_pointer_files() -> list[Path]:
    # CANDIDATE-POINTER-FILES: every location, not only the security-state dir.
    files: list[Path] = []
    seen: set[str] = set()
    override = _security_override_pointer_file()
    ordered = ([override] if override is not None else []) + _default_pointer_files()
    for path in ordered:
        key = os.path.normcase(str(path))
        if key in seen:
            continue
        seen.add(key)
        files.append(path)
    return files


def candidate_pointer_paths() -> list[Path]:
    """Every pointer location the guard consults. Used by the family test."""
    return list(_candidate_pointer_files())


def _existing_pointer_rejected() -> bool:
    """True when a pointer file exists but cannot be used.

    Malformed, symlinked (including a dangling symlink), unreadable, or naming
    something that is not a vault directory. Checked at every candidate
    location. A missing file is not this case. os.path.lexists counts a broken
    symlink as present.
    """
    from scripts.config import read_persisted_vault_dir

    for path in _candidate_pointer_files():
        if not os.path.lexists(path):  # LEXISTS-NOT-EXISTS: a broken symlink still counts.
            continue
        if read_persisted_vault_dir(path) is None:
            return True
    return False


def _pointer_realpaths() -> list[Path]:
    from scripts.config import read_persisted_vault_dir

    found: list[Path] = []
    seen: set[Path] = set()

    def add(value: str | None) -> None:
        if not value:
            return
        try:
            resolved = Path(value).resolve()
        except RuntimeError:
            _refuse_vault_guard()
        except OSError:
            return
        if resolved in seen:
            return
        seen.add(resolved)
        found.append(resolved)

    for path in _candidate_pointer_files():
        add(read_persisted_vault_dir(path))
    return found


def refuse_temp_overlap_with_pointer() -> None:
    """Refuse before any temp directory is created.

    An unmarked vault is refused whatever pointer is visible. A pointer that
    names some other directory is not proof that BRAIN_VAULT_DIR is a copy.
    A marked disposable vault may run only when it is not a pointer vault and
    the temp directories are outside it and outside every pointer vault.
    There is no RUNNER_TEMP, CI, or directory-name exemption. A symlink loop
    refuses. The refusal line does not include a path.
    """
    raw = os.environ.get("BRAIN_VAULT_DIR")
    if brain_vault_dir_refused(raw):
        return
    if _existing_pointer_rejected():
        _refuse_vault_guard()
    pointers = _pointer_realpaths()
    vault_path = Path(str(raw))
    try:
        vault_path.expanduser().resolve()
    except (OSError, RuntimeError):
        _refuse_vault_guard()
    # VAULT-EQUALS-POINTER: the vault variable realpath is the pointer vault.
    for pointer_r in pointers:
        if realpath_inside(vault_path, pointer_r):
            _refuse_vault_guard()
    # EQUAL-VAULT-STILL-CHECKS-TEMP: a copy vault still refuses a temp dir on the pointer.
    for key in ("TMPDIR", "TEMP", "TMP"):
        temp_raw = os.environ.get(key)
        if temp_raw is None or temp_raw == "":
            continue
        temp = Path(temp_raw)
        # BLANK-TEMP-IS-A-NAME: nil, undefined, U+3164, U+115F, U+FFA0, and U+2800 are not skipped.
        blank_token = temp_name_is_blank_token(temp_raw)
        for pointer_r in pointers:
            overlap = temp_path_overlaps_pointer(temp, pointer_r)
            if overlap or (blank_token and overlap):
                _refuse_vault_guard()
        if temp_path_is_inside_vault(temp, vault_path):
            _refuse_vault_guard()
    if not vault_has_disposable_mark(vault_path):
        _refuse_vault_guard()  # UNMARKED-VAULT-FAIL-CLOSED


def refuse_before_temp_write() -> None:
    """Exit 2 before mkdtemp or any other smoke write."""
    refuse_plain_default_vault_dir()
    refuse_temp_overlap_with_pointer()


_ORIGINAL_MKDTEMP = tempfile.mkdtemp


def _selected_temp_raw() -> str | None:
    for key in ("TMPDIR", "TEMP", "TMP"):
        value = os.environ.get(key)
        if value is None or value == "":
            continue
        return value
    return None


def _pin_temp_dir() -> str:
    """Resolve the temp directory once, then open that path before mkdtemp.

    mkdtemp then receives the resolved path, not the environment variable.
    A later flip of a symlink does not redirect the write. Where the OS has
    O_NOFOLLOW, a path that became a symlink fails closed.
    """
    raw = _selected_temp_raw()
    if raw is None:
        path = _system_temp_ignoring_env()
    else:
        try:
            path = Path(raw).expanduser().resolve()
        except (OSError, RuntimeError):
            _refuse_vault_guard()
    refuse_before_temp_write()
    pinned = str(path)
    if hasattr(os, "O_NOFOLLOW"):
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | os.O_NOFOLLOW
        try:
            fd = os.open(pinned, flags)
        except OSError:
            _refuse_vault_guard()
        else:
            os.close(fd)
    return pinned


def guarded_mkdtemp(*args: object, **kwargs: object):
    # REFUSE-BEFORE-MKDTEMP: exit before the directory exists.
    # TemporaryDirectory calls mkdtemp(suffix, prefix, dir) with dir None.
    refuse_before_temp_write()
    if len(args) >= 3:
        if args[2] is None:
            args = (args[0], args[1], _pin_temp_dir())
    elif kwargs.get("dir") is None:
        kwargs = dict(kwargs)
        kwargs["dir"] = _pin_temp_dir()
    return _ORIGINAL_MKDTEMP(*args, **kwargs)


def install_temp_write_hook() -> None:
    """Route later mkdtemp calls through the refusal. A second call is a no-op."""
    if tempfile.mkdtemp is not guarded_mkdtemp:
        tempfile.mkdtemp = guarded_mkdtemp


def install_smoke_guard() -> None:
    """Hook temp creation, then refuse. Script entry and main() call this first.

    After the refusal checks pass, the temp path is resolved once and the
    process temp variables are replaced with that path.
    """
    install_temp_write_hook()
    refuse_before_temp_write()
    _pin_temp_dir()


def _env_vault_roots() -> list[Path]:
    """Vault roots named by BRAIN_VAULT_DIR. Does not read a pointer file."""
    raw = os.environ.get("BRAIN_VAULT_DIR")
    if brain_vault_dir_refused(raw):
        return []
    try:
        return [Path(str(raw)).expanduser().resolve()]
    except OSError:
        return []


def _system_temp_ignoring_env() -> Path:
    saved = {key: os.environ.get(key) for key in ("TMPDIR", "TEMP", "TMP")}
    try:
        for key in saved:
            os.environ.pop(key, None)
        tempfile.tempdir = None
        return Path(tempfile.gettempdir()).resolve()
    finally:
        tempfile.tempdir = None
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def scratch_parent() -> Path:
    """A directory whose children are outside every BRAIN_VAULT_DIR vault.

    The first candidate is the system temp directory with TMPDIR, TEMP, and
    TMP ignored, so a temp dir at <vault>/notes does not receive scratch in
    its parent (the vault). A candidate that resolves inside the vault is
    skipped, including one whose spelling looks outside.
    """
    forbidden = _env_vault_roots()
    candidates: list[Path] = [_system_temp_ignoring_env()]
    for key in ("TMPDIR", "TEMP", "TMP"):
        raw = (os.environ.get(key) or "").strip()
        if not raw:
            continue
        try:
            node = Path(raw).expanduser().resolve()
        except OSError:
            continue
        for _ in range(8):
            parent = node.parent
            if parent == node:
                break
            candidates.append(parent)
            node = parent
    seen: set[Path] = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if any(realpath_inside(resolved, root) for root in forbidden):
            continue
        probe = resolved / ".sb-svg3-probe"
        try:
            probe.mkdir(exist_ok=True)
            try:
                probe_r = probe.resolve()
            finally:
                probe.rmdir()
        except OSError:
            continue
        if any(realpath_inside(probe_r, root) for root in forbidden):
            continue
        return resolved
    raise RuntimeError("no scratch directory outside the vault")


def make_scratch_dir(prefix: str) -> str:
    """Create a scratch directory outside the vault and return its path.

    The new directory is removed by the caller. If it resolves inside a vault
    root, it is deleted and the call fails.
    """
    parent = scratch_parent()
    made = Path(tempfile.mkdtemp(prefix=prefix, dir=str(parent)))
    try:
        resolved = made.resolve()
    except OSError:
        resolved = made
    if any(realpath_inside(resolved, root) for root in _env_vault_roots()):
        import shutil

        shutil.rmtree(made, ignore_errors=True)
        raise RuntimeError("scratch resolved inside the vault")
    return str(made)
