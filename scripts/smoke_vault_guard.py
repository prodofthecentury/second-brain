"""Pre-config vault guard for smoke_test.

Refuse accidental live-vault smoke runs before scripts.config binds BRAIN_DIR.
Threat model: accidental misconfiguration. Both path sides resolve first (DE-18).
Reading vault-path.txt and resolving its target is an intentional read-only
identity check; this module does not claim zero filesystem touch of the live path.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path


def refusal_line(code: str) -> str:
    return f"VAULT_GUARD: refused {code}"


def _repo() -> Path:
    return Path(__file__).resolve().parents[1]


def path_key(value: str | Path) -> str:
    """Case-folded path key after symlink/junction resolve (measure_laptop shape)."""
    text = str(value).strip().replace("\\", "/")
    if os.name != "nt" and len(text) >= 2 and text[1] == ":" and text[0].isalpha():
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
    resolved = Path(value).expanduser().resolve(strict=False)
    return os.path.normpath(str(resolved)).replace("\\", "/").casefold()


def same_path(left: str | Path, right: str | Path) -> bool:
    return path_key(left) == path_key(right)


def path_contains(parent: str | Path, child: str | Path) -> bool:
    """True when child is strictly inside parent after resolve."""
    parent_key = path_key(parent).rstrip("/")
    child_key = path_key(child).rstrip("/")
    if parent_key == child_key:
        return False
    prefix = parent_key + "/"
    return child_key.startswith(prefix)


def _pointer_file() -> Path:
    override = (os.environ.get("BRAIN_SECURITY_STATE_DIR") or "").strip()
    if override:
        return Path(override).expanduser().resolve(strict=False) / "vault-path.txt"
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        return (base / "SecondBrain" / "security" / "vault-path.txt").expanduser()
    xdg = (os.environ.get("XDG_STATE_HOME") or "").strip()
    base = Path(xdg) if xdg else (Path.home() / ".local" / "state")
    return (base / "SecondBrain" / "security" / "vault-path.txt").expanduser()


def read_pointer_text() -> str | None:
    """Read vault-path.txt without importing scripts.config."""
    target = _pointer_file()
    try:
        if not target.is_file() or target.is_symlink():
            return None
        raw = target.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    cleaned = raw.strip()
    if not cleaned or any(ch in cleaned for ch in "\n\r\x00"):
        return None
    return str(Path(cleaned).expanduser())


def default_installed_vault_dirs() -> list[Path]:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return [Path(base) / "SecondBrain" / "brain"]
    if sys.platform == "darwin":
        return [Path.home() / "Library" / "Application Support" / "SecondBrain" / "brain"]
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return [Path(base).expanduser() / "second-brain" / "brain"]


def live_vault_candidates(repo: Path | None = None) -> list[Path]:
    root = repo or _repo()
    found: list[Path] = [root / "brain", *default_installed_vault_dirs()]
    pointer = read_pointer_text()
    if pointer:
        found.append(Path(pointer))
    return found


def tempfile_gettempdir() -> str:
    return tempfile.gettempdir()


def _home_path() -> Path | None:
    home = (os.environ.get("HOME") or os.environ.get("USERPROFILE") or "").strip()
    if not home:
        try:
            home = str(Path.home())
        except (OSError, RuntimeError):
            return None
    return Path(home).expanduser()


def _sensitive_paths(repo: Path) -> list[Path]:
    found: list[Path] = [repo, *live_vault_candidates(repo)]
    home = _home_path()
    if home is not None:
        found.append(home)
    return found


def _overlaps_sensitive(path: Path, repo: Path) -> bool:
    """True when a candidate temp root is unsafe relative to repo/live/home.

    Home is special: GHA ``RUNNER_TEMP`` and many local temp dirs live under
    ``$HOME``. Reject home itself (or a root that contains home) as a temp root,
    but do not reject a path merely because it sits inside home.
    """
    home = _home_path()
    home_key = path_key(home) if home is not None else None
    for other in _sensitive_paths(repo):
        try:
            resolved = Path(other).expanduser().resolve(strict=False)
        except OSError:
            continue
        if same_path(path, resolved) or path_contains(path, resolved):
            return True
        # Skip "temp root is inside $HOME" — that is the normal CI shape.
        if home_key is not None and path_key(resolved) == home_key:
            continue
        if path_contains(resolved, path):
            return True
    return False


def accepted_temp_roots(repo: Path | None = None) -> list[Path]:
    """Resolved temp roots that are safe to host a vault copy."""
    root = repo or _repo()
    raws = [tempfile_gettempdir()]
    for key in ("RUNNER_TEMP", "TMPDIR", "TEMP", "TMP"):
        value = (os.environ.get(key) or "").strip()
        if value:
            raws.append(value)
    accepted: list[Path] = []
    seen: set[str] = set()
    for raw in raws:
        text = (raw or "").strip()
        if not text:
            continue
        expanded = Path(text).expanduser()
        if not expanded.is_absolute():
            continue
        try:
            resolved = expanded.resolve(strict=False)
            if not resolved.is_dir():
                continue
        except OSError:
            continue
        if same_path(resolved, Path("/")):
            continue
        if _overlaps_sensitive(resolved, root):
            continue
        key = path_key(resolved)
        if key in seen:
            continue
        seen.add(key)
        accepted.append(resolved)
    return accepted


def _relation(vault: Path, other: Path) -> str | None:
    if same_path(vault, other):
        return "equals_live_vault"
    if path_contains(other, vault):
        return "inside_live_vault"
    if path_contains(vault, other):
        return "contains_live_vault"
    return None


def vault_refusal(repo: str | Path | None = None) -> str | None:
    """Return a refusal code, or None when smoke_test may continue."""
    root = Path(repo) if repo is not None else _repo()
    raw = (os.environ.get("BRAIN_VAULT_DIR") or "").strip()
    if not raw:
        return "unset"
    vault = Path(raw).expanduser().resolve(strict=False)
    try:
        if not vault.is_dir():
            return "not_directory"
    except OSError:
        return "not_directory"
    # Live overlap before not_temp so a symlink-under-temp to the live vault
    # reports equals_live_vault rather than not_temp.
    for live in live_vault_candidates(root):
        try:
            resolved_live = Path(live).expanduser().resolve(strict=False)
        except OSError:
            continue
        code = _relation(vault, resolved_live)
        if code:
            return code
    if same_path(vault, root) or path_contains(root, vault) or path_contains(vault, root):
        return "repo_root"
    roots = accepted_temp_roots(root)
    if not roots or not any(path_contains(temp_root, vault) for temp_root in roots):
        return "not_temp"
    return None


def enforce_smoke_vault_guard() -> None:
    code = vault_refusal()
    if code:
        sys.stdout.write(refusal_line(code) + "\n")
        raise SystemExit(2)
