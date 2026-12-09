"""Refuse a smoke vault copy before any write.

A refusal is exit 2 and writes nothing, including the marker state directory.
The config module is not loaded before that decision. Claims about a run are
UNVERIFIED until a different bot re-runs them.
"""

from __future__ import annotations

import hashlib
import os
import stat
import time
from collections.abc import Callable, Mapping

MARKER_NAME = ".sb-vault-copy"
STATE_DIR_NAME = ".sb-copy-state"
_MAX_POINTER_BYTES = 4096
_MAX_AGE_S = 24 * 60 * 60

# Write-path context. Tests may set "before_recheck", "after_verify_config",
# and "after_component_walk" (the gap after the last symlink walk).
_write_ctx: dict = {
    "before_recheck": None,
    "after_verify_config": None,
    "after_component_walk": None,
    "called": [],
    "target": None,
    "live": None,
    "lives": [],
    "pin": None,
    "pin_path": None,
    "dir_pin": None,
}


def _env(env: Mapping[str, str] | None) -> Mapping[str, str]:
    return os.environ if env is None else env


def _expand(text: str, env: Mapping[str, str]) -> str:
    if text == "~" or text.startswith("~/") or text.startswith("~\\"):
        home = (env.get("HOME") or "").strip() or str(os.path.expanduser("~"))
        if text == "~":
            return home
        return str(os.path.join(home, text[2:].replace("\\", "/")))
    return text


def _is_drive_or_unc(text: str) -> bool:
    norm = text.replace("\\", "/")
    if norm.startswith("//?/"):
        norm = norm[4:]
    if norm.startswith("//") and len(norm) > 2:
        return True
    return len(norm) >= 2 and norm[0].isalpha() and norm[1] == ":"


def path_key(value: os.PathLike[str] | str, env: Mapping[str, str] | None = None) -> str:
    """Realpath both sides, then casefold. Drive and UNC forms stay lexical off Windows."""
    env = _env(env)
    text = _expand(str(value).strip(), env).replace("\\", "/")
    if text.startswith("//?/"):
        text = text[4:]
    if os.name != "nt" and _is_drive_or_unc(text) and not text.startswith("//"):
        parts: list[str] = []
        for part in text[2:].split("/"):
            if part in ("", "."):
                continue
            if part == "..":
                if parts:
                    parts.pop()
                continue
            parts.append(part)
        return (text[0] + ":/" + "/".join(parts)).casefold()
    if os.name != "nt" and text.startswith("//") and not text.startswith("///"):
        # UNC. Do not join it onto the local cwd.
        parts = [part for part in text.split("/") if part not in ("", ".")]
        return ("//" + "/".join(parts)).casefold()
    resolved = os.path.realpath(text)
    return os.path.normpath(resolved).replace("\\", "/").casefold()


def relation(left: os.PathLike[str] | str, right: os.PathLike[str] | str, env: Mapping[str, str] | None = None) -> str | None:
    """Return equal, inside (left inside right), contains (left contains right), or None."""
    a = path_key(left, env).rstrip("/")
    b = path_key(right, env).rstrip("/")
    if a == b:
        return "equal"
    if a.startswith(b + "/"):
        return "inside"
    if b.startswith(a + "/"):
        return "contains"
    return None


def _hits_live(path: os.PathLike[str] | str, lives: list[str], env: Mapping[str, str] | None = None) -> bool:
    """True when path equals, is inside, or contains any configured live vault."""
    for live in lives:
        if relation(path, live, env) is not None:
            return True
    return False


def is_symlink(path: os.PathLike[str] | str) -> bool:
    try:
        return os.path.islink(os.fspath(path))
    except OSError:
        return False


def _refuse_pinned() -> None:
    """Re-check the pinned directory inode. A symlink or a replaced directory refuses."""
    pin = _write_ctx.get("pin")
    target = _write_ctx.get("pin_path")
    if pin is None or target is None:
        return
    if is_symlink(target):
        raise SystemExit(2)
    try:
        st = os.lstat(os.fspath(target))
    except OSError:
        raise SystemExit(2)
    dev, ino = pin
    if st.st_dev != dev or st.st_ino != ino:
        raise SystemExit(2)


def _refuse_config() -> None:
    """Re-check the live-vault relation of the write target."""
    target = _write_ctx.get("target")
    live = _write_ctx.get("live")
    if target is None or live is None:
        raise SystemExit(2)
    if is_symlink(target):
        raise SystemExit(2)
    pool = list(_write_ctx.get("lives") or [])
    if live not in pool:
        pool.append(live)
    try:
        hit = _hits_live(target, pool)
    except OSError:
        raise SystemExit(2)
    if hit:
        raise SystemExit(2)


def verify_pinned() -> None:
    _write_ctx.setdefault("called", []).append("verify_pinned")
    _refuse_pinned()


def verify_config() -> None:
    _write_ctx.setdefault("called", []).append("verify_config")
    _refuse_config()


def _split_below_anchor(path: str) -> tuple[str, list[str]]:
    """Anchor at the copy's parent and list every component below it.

    For the paths this guard writes, that parent is the directory above the
    destination's own parent (marker is copy/name, state is
    parent/.sb-copy-state/name). Ancestors of the anchor are not walked.
    """
    parent = os.path.dirname(path) or "."
    name = os.path.basename(path)
    if not name or name in (".", ".."):
        raise SystemExit(2)
    grand = os.path.dirname(parent)
    base = os.path.basename(parent)
    if grand and base and base not in (".", "..") and parent != grand:
        return grand, [base, name]
    return parent, [name]


def _refuse_symlink_components(path: str) -> None:
    """Refuse a symlink on every component from the copy's parent downward.

    O_NOFOLLOW on the final component is not the only check. Replacing the
    anchor itself with a symlink before the directory fd is opened is
    temp_root_symlink_before_dirfd_window, and this card does not call it closed.
    """
    anchor, parts = _split_below_anchor(path)
    if is_symlink(anchor):
        raise SystemExit(2)
    current = anchor
    for part in parts:
        current = os.path.join(current, part)
        if is_symlink(current):
            raise SystemExit(2)


def _consume_after_walk() -> None:
    """Run a test hook in the gap after the last component walk, before the syscall."""
    hook = _write_ctx.get("after_component_walk")
    if hook is None:
        return
    _write_ctx["after_component_walk"] = None
    hook()


def _open_from_anchor(anchor: str, parts: list[str], flags: int, mode: int) -> int:
    """Open one component at a time from a directory fd on the anchor.

    Where os.O_NOFOLLOW is absent, a symlink swapped in after the walk and
    before this open is post_walk_pre_open_symlink_window. That window is not closed.
    """
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    if not _dirfd_open_supported():
        path = anchor
        for part in parts[:-1]:
            path = os.path.join(path, part)
        try:
            held = os.lstat(path)
        except OSError:
            raise SystemExit(2)
        _held_dir_matches_pin(held)
        try:
            fd = os.open(os.path.join(path, parts[-1]), flags | nofollow, mode)
        except OSError:
            raise SystemExit(2)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_dev != held.st_dev:
            os.close(fd)
            raise SystemExit(2)
        return fd
    try:
        dirfd = os.open(anchor, _dir_flags())
    except OSError:
        raise SystemExit(2)
    try:
        for part in parts[:-1]:
            nxt = os.open(part, _dir_flags() | nofollow, dir_fd=dirfd)
            os.close(dirfd)
            dirfd = nxt
        held = os.fstat(dirfd)
        _held_dir_matches_pin(held)
        fd = os.open(parts[-1], flags | nofollow, mode, dir_fd=dirfd)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_dev != held.st_dev:
            os.close(fd)
            raise SystemExit(2)
        return fd
    except OSError:
        raise SystemExit(2)
    finally:
        os.close(dirfd)


def _dir_flags() -> int:
    flags = os.O_RDONLY
    directory = getattr(os, "O_DIRECTORY", 0)
    return flags | directory


def _dirfd_open_supported() -> bool:
    """dir_fd is a Unix parameter. Windows opens the path after the walk."""
    return os.name != "nt" and getattr(os, "O_DIRECTORY", 0) != 0


def _remember_dir_pin(path: str) -> None:
    """Pin the parent directory before the post-walk gap. The open must land there."""
    parent = os.path.dirname(path) or "."
    if is_symlink(parent):
        raise SystemExit(2)
    try:
        st = os.lstat(parent)
    except OSError:
        raise SystemExit(2)
    if not stat.S_ISDIR(st.st_mode):
        raise SystemExit(2)
    _write_ctx["dir_pin"] = (st.st_dev, st.st_ino)


def _held_dir_matches_pin(st: os.stat_result) -> None:
    """Refuse when the held directory fd is not the pinned parent."""
    pin = _write_ctx.get("dir_pin")
    if pin is not None and (st.st_dev, st.st_ino) != pin:
        raise SystemExit(2)


def _open_nofollow(path: str, flags: int, mode: int = 0o644) -> int:
    """Walk every component, then open. A post-walk swap is the caller's gap.

    Where os.O_NOFOLLOW is absent, a symlink swapped in after the walk and
    before this open is post_walk_pre_open_symlink_window. That window is not closed.
    The held directory fd is checked against the pin taken before that gap, so a
    followed symlink cannot receive .sb-vault-copy.
    """
    _remember_dir_pin(path)
    _refuse_symlink_components(path)
    _consume_after_walk()
    anchor, parts = _split_below_anchor(path)
    return _open_from_anchor(anchor, parts, flags, mode)


def recheck_then(path: os.PathLike[str] | str, op: Callable[[], None], *, live: os.PathLike[str] | str) -> None:
    """Re-check, let a test swap after verify_config, then refuse symlinks and run op."""
    path_s = os.fspath(path)
    _write_ctx["target"] = path_s
    _write_ctx["live"] = os.fspath(live)
    existing = [os.fspath(item) for item in (_write_ctx.get("lives") or [])]
    if os.fspath(live) not in existing:
        existing.append(os.fspath(live))
    _write_ctx["lives"] = existing
    _write_ctx["called"] = []
    pin_path = path_s
    _write_ctx["pin_path"] = pin_path
    try:
        pinned = os.lstat(pin_path)
        _write_ctx["pin"] = (pinned.st_dev, pinned.st_ino)
    except OSError:
        _write_ctx["pin"] = None
    before = _write_ctx.get("before_recheck")
    if before is not None:
        _write_ctx["before_recheck"] = None
        before()
    verify_pinned()  # re-check before write
    verify_config()  # re-check before write
    after = _write_ctx.get("after_verify_config")
    if after is not None:
        _write_ctx["after_verify_config"] = None
        after()
    _refuse_symlink_components(_write_ctx.get("target") or path_s)
    op()


def _pointer_paths(env: Mapping[str, str]) -> list[str]:
    """Every pointer file that can name a live vault. A decoy does not hide the others."""
    env = _env(env)
    paths: list[str] = []
    override = (env.get("BRAIN_SECURITY_STATE_DIR") or "").strip()
    if override:
        paths.append(os.path.join(override, "vault-path.txt"))
    local = (env.get("LOCALAPPDATA") or "").strip()
    if local or os.name == "nt":
        if not local:
            local = os.path.join(os.path.expanduser("~"), "AppData", "Local")
        paths.append(os.path.join(local, "SecondBrain", "security", "vault-path.txt"))
    xdg = (env.get("XDG_STATE_HOME") or "").strip()
    if not xdg:
        xdg = os.path.join(os.path.expanduser("~"), ".local", "state")
    paths.append(os.path.join(xdg, "SecondBrain", "security", "vault-path.txt"))
    return paths


def pointer_file(env: Mapping[str, str] | None = None) -> os.PathLike[str]:
    paths = _pointer_paths(_env(env))
    if not paths:
        raise SystemExit(2)
    return paths[0]


def _absolute_form(body: str) -> bool:
    if body == "~" or body.startswith("~/") or body.startswith("~\\"):
        return True
    if _is_drive_or_unc(body):
        return True
    return os.path.isabs(body)


def _parse_pointer(path: str, env: Mapping[str, str]) -> str:
    """Return the realpath named by one pointer file, or exit 2. Does not write."""
    if is_symlink(path) or not os.path.isfile(path):
        raise SystemExit(2)
    try:
        st = os.lstat(path)
    except OSError:
        raise SystemExit(2)
    if not stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):
        raise SystemExit(2)
    if (st.st_mode & 0o777) == 0 or st.st_size <= 0 or st.st_size > _MAX_POINTER_BYTES:
        raise SystemExit(2)
    try:
        with open(path, "rb") as handle:
            raw = handle.read(_MAX_POINTER_BYTES + 1)
    except OSError:
        raise SystemExit(2)
    if len(raw) > _MAX_POINTER_BYTES:
        raise SystemExit(2)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise SystemExit(2)
    if "\x00" in text:
        raise SystemExit(2)
    lines = text.splitlines()
    if len(lines) != 1:
        raise SystemExit(2)
    body = lines[0].strip()
    if not body or not _absolute_form(body):
        raise SystemExit(2)
    target = _expand(body, env)
    if is_symlink(target) or not os.path.isdir(target):
        raise SystemExit(2)
    return os.path.realpath(target)


def load_lives(env: Mapping[str, str] | None = None) -> list[str]:
    """Every vault named by a present pointer. Missing files are skipped. Does not write."""
    env = _env(env)
    lives: list[str] = []
    for path in _pointer_paths(env):
        if not os.path.lexists(path):
            continue
        live = _parse_pointer(path, env)
        if live not in lives:
            lives.append(live)
    if not lives:
        raise SystemExit(2)
    return lives


def load_pointer(env: Mapping[str, str] | None = None):
    """Return one pointer vault, or exit 2. Callers that refuse use load_lives."""
    return load_lives(env)[0]


def live_vault_refusal_passes(copy: os.PathLike[str] | str, env: Mapping[str, str] | None = None) -> bool:
    """True only when the copy is known not to be any pointer vault. Does not write."""
    try:
        lives = load_lives(env)
    except SystemExit:
        return False
    if is_symlink(copy):
        return False
    if _hits_live(copy, lives, env):
        return False
    return True


def _temp_values(env: Mapping[str, str]) -> list[tuple[str, str]]:
    found = []
    for key in ("TMPDIR", "TEMP", "TMP"):
        val = (env.get(key) or "").strip()
        if val:
            found.append((key, val))
    return found


def active_temp_root(env: Mapping[str, str] | None = None) -> str:
    env = _env(env)
    for _key, val in _temp_values(env):
        return val
    import tempfile

    return tempfile.gettempdir()


def _refuse_temp(env: Mapping[str, str], live: str) -> None:
    for _key, val in _temp_values(env):
        if is_symlink(val) or relation(val, live, env) is not None:
            raise SystemExit(2)


def _refuse_temp_for_lives(env: Mapping[str, str], lives: list[str]) -> None:
    for item in lives:
        _refuse_temp(env, item)


def _refuse_vault_shaped(copy: str, lives: list[str]) -> None:
    """Refuse SecondVault and a temp child that reuses a live vault's basename."""
    try:
        base = os.path.basename(os.path.realpath(copy))
    except OSError:
        base = os.path.basename(copy)
    folded = base.casefold()
    if folded == "secondvault":
        raise SystemExit(2)
    for live in lives:
        if os.path.basename(os.fspath(live)).casefold() == folded and relation(copy, live) is None:
            raise SystemExit(2)


def _strict_child(child: str, parent: str, env: Mapping[str, str]) -> bool:
    return relation(child, parent, env) == "inside"


def state_path_for(copy: os.PathLike[str] | str, marker_payload: bytes) -> str:
    parent = os.path.realpath(os.path.dirname(os.fspath(copy)) or ".")
    digest = hashlib.sha256(marker_payload).hexdigest()
    return os.path.join(parent, STATE_DIR_NAME, digest)


def _token_from_bytes(data: bytes) -> str | None:
    if data.count(b"\n") != 1 or not data.endswith(b"\n"):
        return None
    token = data[:-1]
    if len(token) != 64 or any(byte not in b"0123456789abcdef" for byte in token):
        return None
    return token.decode("ascii")


def _mkdir(path: str, live: str) -> None:
    def op() -> None:
        _refuse_symlink_components(path)
        _consume_after_walk()
        if os.path.isdir(path) and not is_symlink(path):
            return
        anchor, parts = _split_below_anchor(path)
        nofollow = getattr(os, "O_NOFOLLOW", 0)
        if not _dirfd_open_supported():
            try:
                os.mkdir(path)
            except FileExistsError:
                if is_symlink(path) or not os.path.isdir(path):
                    raise SystemExit(2)
            except OSError:
                raise SystemExit(2)
            return
        try:
            dirfd = os.open(anchor, _dir_flags())
        except OSError:
            raise SystemExit(2)
        try:
            for part in parts[:-1]:
                nxt = os.open(part, _dir_flags() | nofollow, dir_fd=dirfd)
                os.close(dirfd)
                dirfd = nxt
            os.mkdir(parts[-1], dir_fd=dirfd)
        except FileExistsError:
            if is_symlink(path) or not os.path.isdir(path):
                raise SystemExit(2)
        except OSError:
            raise SystemExit(2)
        finally:
            os.close(dirfd)

    recheck_then(path, op, live=live)


def _write_new(path: str, data: bytes, live: str) -> None:
    def op() -> None:
        # O_BINARY keeps the token's single newline. Without it, Windows text
        # mode stores CR LF and the 64-hex token check fails.
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        fd = _open_nofollow(path, flags)
        try:
            written = os.write(fd, data)
            if written != len(data):
                raise SystemExit(2)
        finally:
            os.close(fd)

    recheck_then(path, op, live=live)


def _unlink(path: str, live: str) -> None:
    def op() -> None:
        _refuse_symlink_components(path)
        _consume_after_walk()
        anchor, parts = _split_below_anchor(path)
        nofollow = getattr(os, "O_NOFOLLOW", 0)
        if not _dirfd_open_supported():
            try:
                os.unlink(path)
            except OSError:
                raise SystemExit(2)
            return
        try:
            dirfd = os.open(anchor, _dir_flags())
        except OSError:
            raise SystemExit(2)
        try:
            for part in parts[:-1]:
                nxt = os.open(part, _dir_flags() | nofollow, dir_fd=dirfd)
                os.close(dirfd)
                dirfd = nxt
            os.unlink(parts[-1], dir_fd=dirfd)
        except OSError:
            raise SystemExit(2)
        finally:
            os.close(dirfd)

    recheck_then(path, op, live=live)


def _check_state(state: str, token: str, copy: str) -> None:
    if is_symlink(state) or not os.path.isfile(state):
        raise SystemExit(2)
    try:
        with open(state, "r", encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        raise SystemExit(2)
    lines = text.splitlines()
    if len(lines) != 5:
        raise SystemExit(2)
    got_token, real, dev, ino, marked = lines
    if got_token != token or real != os.path.realpath(copy):
        raise SystemExit(2)
    try:
        st = os.lstat(copy)
        if int(dev) != st.st_dev or int(ino) != st.st_ino:
            raise SystemExit(2)
        age = time.time() - int(marked)
    except (OSError, ValueError):
        raise SystemExit(2)
    if age >= _MAX_AGE_S or age < -300:
        raise SystemExit(2)


def marker_ok(copy: str, live: str) -> str:
    """Return the state path when marker (a) checks out. Does not write."""
    marker = os.path.join(copy, MARKER_NAME)
    if is_symlink(marker) or not os.path.isfile(marker):
        raise SystemExit(2)
    try:
        with open(marker, "rb") as handle:
            data = handle.read()
    except OSError:
        raise SystemExit(2)
    token = _token_from_bytes(data)
    if token is None:
        raise SystemExit(2)
    state = state_path_for(copy, data)
    if relation(state, live) is not None or relation(os.path.dirname(state), live) is not None:
        raise SystemExit(2)
    _check_state(state, token, copy)
    return state


def _inside_or_equal(child: str, parent: str, env: Mapping[str, str]) -> bool:
    return relation(child, parent, env) in ("inside", "equal")


def _windows_spelled(text: str) -> bool:
    raw = text.strip()
    if raw.startswith("\\\\?\\") or raw.startswith("//?/"):
        return True
    return _is_drive_or_unc(raw)


def _refuse_mark_spelling(text: str) -> None:
    """Refuse Windows spellings before any create. On Windows a real temp child stays."""
    raw = text.strip()
    extended = raw.startswith("\\\\?\\") or raw.startswith("//?/")
    if extended:
        raise SystemExit(2)
    if os.name != "nt" and _windows_spelled(raw):
        raise SystemExit(2)
    if os.name == "nt" and raw.startswith("\\\\"):
        raise SystemExit(2)


def _under_repo_checkout(path: str) -> bool:
    """True when path is a git checkout or sits inside one. Does not write."""
    current = os.path.realpath(path)
    for _ in range(32):
        git = os.path.join(current, ".git")
        if os.path.isdir(git) or os.path.isfile(git):
            return True
        parent = os.path.dirname(current)
        if parent == current:
            return False
        current = parent
    return False


def create_marker(copy: os.PathLike[str] | str, env: Mapping[str, str] | None = None) -> None:
    """Write marker (a). Every refusal below happens before any write."""
    env = _env(env)
    copy_s = os.fspath(copy)
    _refuse_mark_spelling(copy_s)
    lives = load_lives(env)
    live = lives[0]
    _write_ctx["lives"] = list(lives)
    if is_symlink(copy_s) or not os.path.isdir(copy_s):
        raise SystemExit(2)
    _refuse_temp_for_lives(env, lives)  # mark temp rule
    if not _strict_child(copy_s, active_temp_root(env), env):
        raise SystemExit(2)
    if _under_repo_checkout(copy_s):
        raise SystemExit(2)
    if _hits_live(copy_s, lives, env):
        raise SystemExit(2)
    _refuse_vault_shaped(copy_s, lives)
    token = os.urandom(32).hex()
    payload = (token + "\n").encode("ascii")
    marker = os.path.join(copy_s, MARKER_NAME)
    state = state_path_for(copy_s, payload)
    state_dir = os.path.dirname(state)
    if _hits_live(marker, lives, env) or _hits_live(state, lives, env) or _hits_live(state_dir, lives, env):
        raise SystemExit(2)
    if _inside_or_equal(state, copy_s, env) or _inside_or_equal(state_dir, copy_s, env):
        raise SystemExit(2)
    _write_new(marker, payload, live)
    if not os.path.isdir(state_dir):
        _mkdir(state_dir, live)
    st = os.lstat(copy_s)
    body = "\n".join([token, os.path.realpath(copy_s), str(st.st_dev), str(st.st_ino), str(int(time.time()))]) + "\n"
    _write_new(state, body.encode("utf-8"), live)


def evaluate(env: Mapping[str, str] | None = None) -> int:
    """Return 0 when a marked copy may continue, else 2. Refusal writes nothing."""
    env = _env(env)
    try:
        lives = load_lives(env)
        live = lives[0]
        _write_ctx["lives"] = list(lives)
        _refuse_temp(env, live)
        _refuse_temp_for_lives(env, lives[1:])
        raw = (env.get("BRAIN_VAULT_DIR") or "").strip()
        if not raw:
            raise SystemExit(2)
        if is_symlink(_expand(raw, env)) or is_symlink(raw):
            raise SystemExit(2)
        if _hits_live(raw, lives, env):
            raise SystemExit(2)
        if not _strict_child(raw, active_temp_root(env), env):
            raise SystemExit(2)
        copy = os.path.realpath(_expand(raw, env))
        if is_symlink(copy) or not os.path.isdir(copy):
            raise SystemExit(2)
        if _hits_live(copy, lives, env):
            raise SystemExit(2)
        _refuse_vault_shaped(copy, lives)
        state = marker_ok(copy, live)
        _unlink(state, live)
    except SystemExit as exc:
        code = exc.code
        if code in (None, 2):
            return 2
        return code if isinstance(code, int) else 2
    return 0


def main(argv: list[str] | None = None) -> int:
    del argv
    return evaluate(os.environ)


if __name__ == "__main__":
    raise SystemExit(main())
