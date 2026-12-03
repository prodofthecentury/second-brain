# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Vault guard for smoke_test and speed_benchmark.

Does not import scripts.config. Reads the pointer file's text and does not
stat, open, or list the directory that file names.
"""

from __future__ import annotations

import atexit
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

AUTO_TOKEN = "VAULT_GUARD: auto_temp_vault"
_AUTO_DIRS: list[str] = []
_AUTO_HOOK = False


def refusal_line(code: str) -> str:
    return f"VAULT_GUARD: refused {code}"


def _repo_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _is_reparse_or_link(path: str) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    if os.name == "nt" and (getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        return True
    return False


def _lex(path: str) -> str:
    """Resolve ancestor symlinks, then keep the final name. Does not stat that name."""
    raw = os.path.abspath(os.path.expanduser(path))
    parent = os.path.dirname(raw)
    base = os.path.basename(raw)
    try:
        parent_real = os.path.realpath(parent) if parent else parent
    except OSError:
        parent_real = parent
    return os.path.normcase(os.path.normpath(os.path.join(parent_real, base)))


def _real(path: str) -> str:
    return os.path.normcase(os.path.normpath(os.path.realpath(os.path.expanduser(path))))


def _security_dir() -> str:
    override = (os.environ.get("BRAIN_SECURITY_STATE_DIR") or "").strip()
    if override:
        return os.path.abspath(os.path.expanduser(override))
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return str(Path(base) / "SecondBrain" / "security")
    base = os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")
    return str(Path(base).expanduser() / "SecondBrain" / "security")


def read_pointer_text() -> str | None:
    """Return the saved path string. Never stats or opens that path."""
    target = os.path.join(_security_dir(), "vault-path.txt")
    parent = os.path.dirname(target)
    try:
        if not os.path.lexists(target) or not os.path.lexists(parent):
            return None
        if _is_reparse_or_link(target) or _is_reparse_or_link(parent):
            return None
        if not stat.S_ISDIR(os.lstat(parent).st_mode):
            return None
        st = os.lstat(target)
        if not stat.S_ISREG(st.st_mode) or st.st_size <= 0 or st.st_size > 4096:
            return None
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        fd = os.open(target, flags)
        try:
            raw = os.read(fd, 4097)
        finally:
            os.close(fd)
    except OSError:
        return None
    if len(raw) > 4096:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if "\x00" in text:
        return None
    cleaned = text.strip()
    if not cleaned or "\r" in cleaned or "\n" in cleaned:
        return None
    return os.path.abspath(os.path.expanduser(cleaned))


def installed_default_path() -> str:
    """Platform data path, including when this checkout has a pyproject.toml."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return str(Path(base) / "SecondBrain" / "brain")
    if sys.platform == "darwin":
        return str(Path.home() / "Library" / "Application Support" / "SecondBrain" / "brain")
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return str(Path(base).expanduser() / "second-brain" / "brain")


_CASEFOLD_CACHE: dict[str, bool] = {}


def _volume_folds_case(parent: str) -> bool:
    """True on Windows and on volumes where Vault and vault are one directory.

    Looks at the parent listing and one differently cased sibling name. It does
    not stat the path being compared.
    """
    if os.name == "nt":
        return True
    key = os.path.normcase(os.path.normpath(parent))
    cached = _CASEFOLD_CACHE.get(key)
    if cached is not None:
        return cached
    folded = False
    try:
        entries = os.listdir(parent)
    except OSError:
        _CASEFOLD_CACHE[key] = False
        return False
    seen = set(entries)
    for entry in entries:
        flipped = entry.swapcase()
        if not flipped or flipped == entry or flipped in seen:
            continue
        try:
            folded = os.path.lexists(os.path.join(parent, flipped))
        except OSError:
            folded = False
        break
    _CASEFOLD_CACHE[key] = folded
    return folded


def _other_key(path: str) -> str:
    """Resolve a pointer, including a symlinked leaf and Windows 8.3 names.

    ``realpath`` stats that path. It does not list or open files inside it.
    """
    try:
        resolved = os.path.realpath(os.path.expanduser(path))
    except OSError:
        resolved = os.path.abspath(os.path.expanduser(path))
    return os.path.normcase(os.path.normpath(resolved))


def _relation(candidate_real: str, other: str) -> str:
    """equal, inside, contains, or distinct."""
    left, right = candidate_real, _other_key(other)
    if _volume_folds_case(os.path.dirname(left)) or _volume_folds_case(os.path.dirname(right)):
        left, right = left.casefold(), right.casefold()  # mut:casefold
    if left == right:
        return "equal"
    try:
        common = os.path.normcase(os.path.commonpath([left, right]))
    except ValueError:
        return "distinct"
    if common == right:
        return "inside"
    if common == left:
        return "contains"
    return "distinct"


def _git_common_dir(repo_root: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", repo_root, "rev-parse", "--git-common-dir"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        proc = None
    if proc is not None and proc.returncode == 0 and proc.stdout.strip():
        text = proc.stdout.strip()
        if not os.path.isabs(text):
            text = os.path.join(repo_root, text)
        return os.path.abspath(text)
    git_path = os.path.join(repo_root, ".git")
    try:
        if not os.path.isfile(git_path) or _is_reparse_or_link(git_path):
            return None
        with open(git_path, encoding="utf-8") as handle:
            line = handle.readline(512).strip()
    except OSError:
        return None
    if not line.startswith("gitdir:"):
        return None
    gitdir = line.split(":", 1)[1].strip()
    if not os.path.isabs(gitdir):
        gitdir = os.path.join(repo_root, gitdir)
    gitdir = os.path.abspath(gitdir)
    parent = os.path.dirname(gitdir)
    if os.path.basename(parent) == "worktrees":
        return os.path.dirname(parent)
    return None


def main_checkout_root(repo_root: str) -> str | None:
    """Main worktree root when `repo_root` is a linked worktree, else None."""
    common = _git_common_dir(repo_root)
    if not common or os.path.basename(os.path.normpath(common)) != ".git":
        return None
    main = os.path.dirname(os.path.abspath(common))
    try:
        if _real(main) == _real(repo_root):
            return None
    except OSError:
        return None
    return main


def _overlap(candidate_real: str, repo_root: str) -> str | None:
    pointer = read_pointer_text()
    if pointer:
        relation = _relation(candidate_real, pointer)
        if relation == "equal":
            return "equals_live_vault"  # mut:equals_live
        if relation == "inside":
            return "inside_live_vault"  # mut:inside_live
        if relation == "contains":
            return "contains_live_vault"  # mut:contains_live
    relation = _relation(candidate_real, installed_default_path())
    if relation in {"equal", "inside", "contains"}:
        return "installed_default"  # mut:installed
    try:
        repo_real = _real(repo_root)
    except OSError:
        return "repo_root"
    if _relation(candidate_real, repo_real) in {"equal", "inside", "contains"}:
        return "repo_root"  # mut:repo_root
    main = main_checkout_root(repo_root)
    if main:
        try:
            brain = os.path.join(_real(main), "brain")
        except OSError:
            return "main_brain"  # mut:main_oserror
        if _relation(candidate_real, brain) in {"equal", "inside", "contains"}:
            return "main_brain"  # mut:main_brain
    return None


def _strict_inside(child_real: str, parent_real: str) -> bool:
    if child_real == parent_real:
        return False
    try:
        return os.path.normcase(os.path.commonpath([child_real, parent_real])) == parent_real
    except ValueError:
        return False


def _fs_root(path: str) -> bool:
    drive, tail = os.path.splitdrive(os.path.normpath(path))
    return tail in {"", "/", "\\"}


def _home_keys() -> set[str]:
    found: set[str] = set()
    for key in ("HOME", "USERPROFILE"):
        raw = (os.environ.get(key) or "").strip()
        if raw:
            found.add(_other_key(raw))
    try:
        found.add(_other_key(str(Path.home())))
    except (OSError, RuntimeError):
        pass
    return found


def _trusted_temp_root(raw: str, repo_root: str, vault_key: str | None) -> str | None:
    """Resolved temp root, or None when the value must not widen the allow set."""
    text = (raw or "").strip()
    if not text or not os.path.isabs(os.path.expanduser(text)):
        return None  # mut:temp_relative
    expanded = os.path.abspath(os.path.expanduser(text))
    if not os.path.isdir(expanded):
        return None  # mut:temp_missing
    try:
        resolved = _real(expanded)
    except OSError:
        return None  # mut:temp_oserror
    if _fs_root(resolved):
        return None  # mut:temp_fs_root
    if resolved in _home_keys():
        return None  # mut:temp_home
    try:
        repo = _real(repo_root)
    except OSError:
        repo = _other_key(repo_root)
    if resolved == repo or _strict_inside(resolved, repo):
        return None  # mut:temp_repo
    main = main_checkout_root(repo_root)
    if main:
        try:
            main_key = _real(main)
        except OSError:
            main_key = _other_key(main)
        if resolved == main_key or _strict_inside(resolved, main_key):
            return None  # mut:temp_main
    if vault_key and (resolved == vault_key or _strict_inside(vault_key, resolved)):
        return None  # mut:temp_vault_ancestor
    return resolved


def _temp_roots(repo_root: str) -> list[str]:
    vault = read_pointer_text()
    vault_key = _other_key(vault) if vault else None
    found: list[str] = []
    system = _trusted_temp_root(tempfile.gettempdir(), repo_root, None)
    if system:
        found.append(system)  # mut:system_temp
    for key in ("RUNNER_TEMP", "TMPDIR", "TEMP", "TMP"):
        value = (os.environ.get(key) or "").strip()
        if not value:
            continue
        trusted = _trusted_temp_root(value, repo_root, vault_key)  # mut:env_temp_keys
        if trusted and trusted not in found:
            found.append(trusted)
    return found


def _symlink_below_temp(path: str, roots: list[str]) -> bool:
    """True when a component inside a trusted temp root is a symlink or junction."""
    current = os.path.abspath(os.path.expanduser(path))
    while True:
        parent = os.path.dirname(current)
        if parent == current:
            return False
        if _is_reparse_or_link(current):
            try:
                parent_key = _real(parent)
            except OSError:
                parent_key = _other_key(parent)
            if any(parent_key == root or _strict_inside(parent_key, root) for root in roots):
                return True  # mut:symlink_component
        current = parent


def _config_loaded() -> str | None:
    if "scripts.config" in sys.modules or "config" in sys.modules:
        return "config_already_imported"  # mut:config_imported
    return None


def lock_resolved_vault(repo_root: str | None = None, *, require_temp: bool) -> str | None:
    """Refuse, or set BRAIN_VAULT_DIR to one resolved real directory."""
    loaded = _config_loaded()
    if loaded:
        return loaded
    raw = (os.environ.get("BRAIN_VAULT_DIR") or "").strip()
    if not raw:
        return "unset" if require_temp else None  # mut:unset
    root = repo_root if repo_root else _repo_root()
    roots = _temp_roots(root)
    if _symlink_below_temp(raw, roots):
        return "symlink"  # mut:symlink
    try:
        resolved = os.path.realpath(os.path.expanduser(raw))
    except OSError:
        return "not_temp" if require_temp else "symlink"  # mut:realpath_oserror
    key = os.path.normcase(os.path.normpath(resolved))
    code = _overlap(key, root)
    if code:
        return code  # mut:overlap
    if require_temp and not any(_strict_inside(key, item) for item in roots):
        return "not_temp"  # mut:not_temp
    os.environ["BRAIN_VAULT_DIR"] = resolved
    return _recheck(resolved, key, root, require_temp)  # mut:recheck_call


def _recheck(resolved: str, key: str, root: str, require_temp: bool) -> str | None:
    if _is_reparse_or_link(resolved):
        return "symlink"  # mut:recheck_symlink
    try:
        again = os.path.normcase(os.path.normpath(os.path.realpath(resolved)))
    except OSError:
        return "symlink"  # mut:recheck_oserror
    if again != key:
        return "symlink"  # mut:recheck_moved
    if require_temp and not any(_strict_inside(again, item) for item in _temp_roots(root)):
        return "not_temp"  # mut:recheck_temp
    return None


def smoke_refusal(repo_root: str | None = None) -> str | None:
    return lock_resolved_vault(repo_root, require_temp=True)


def speed_refusal(repo_root: str | None = None) -> str | None:
    """Overlap check for a caller-set path. Does not create a temp dir."""
    return lock_resolved_vault(repo_root, require_temp=False)


def is_real_empty_dir(path: str) -> bool:
    """True when `path` itself is a real empty directory, not a link or junction.

    An ancestor symlink (macOS ``/tmp``) does not fail the leaf check.
    """
    try:
        if _is_reparse_or_link(path) or not stat.S_ISDIR(os.lstat(path).st_mode):
            return False
        leaf = _real(path)
        via_parent = os.path.normcase(
            os.path.normpath(os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path)))
        )
        if leaf != via_parent or os.listdir(path):
            return False
    except OSError:
        return False
    return True


def _cleanup_auto_dirs() -> None:
    while _AUTO_DIRS:
        shutil.rmtree(_AUTO_DIRS.pop(), ignore_errors=True)


def _exit_refused(code: str, stream: object | None = None) -> None:
    out = stream if stream is not None else sys.stdout
    out.write(refusal_line(code) + "\n")
    out.flush()
    raise SystemExit(2)


def enforce_smoke_vault_guard() -> None:
    code = smoke_refusal()
    if code:
        _exit_refused(code)  # mut:smoke_exit


def enforce_speed_benchmark_vault() -> None:
    """Unset becomes a fresh empty temp dir. The token goes to stderr, not stdout."""
    global _AUTO_HOOK
    loaded = _config_loaded()
    if loaded:
        _exit_refused(loaded, sys.stderr)  # mut:speed_config
    if not (os.environ.get("BRAIN_VAULT_DIR") or "").strip():
        path = tempfile.mkdtemp(prefix="sb-speed-vault-")
        if not is_real_empty_dir(path):
            shutil.rmtree(path, ignore_errors=True)
            _exit_refused("auto_temp", sys.stderr)  # mut:auto_temp
        os.environ["BRAIN_VAULT_DIR"] = os.path.realpath(path)
        _AUTO_DIRS.append(os.environ["BRAIN_VAULT_DIR"])
        if not _AUTO_HOOK:
            atexit.register(_cleanup_auto_dirs)
            _AUTO_HOOK = True
        sys.stderr.write(AUTO_TOKEN + "\n")
        sys.stderr.flush()
    code = speed_refusal()
    if code:
        _exit_refused(code, sys.stderr)  # mut:speed_caller
