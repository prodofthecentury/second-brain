"""Give smoke_test.py a vault it made itself, and nothing else.

Import and call ``guard_smoke_vault()`` before any other ``scripts.*`` module.
It refuses (exit 2) when ``BRAIN_VAULT_DIR`` comes from outside or a vault
module is already loaded. Otherwise it makes a fresh ``sb-smoke-vault-*``
folder directly under the resolved temp root, pins its realpath and
``st_dev``/``st_ino``, and exports that realpath as ``BRAIN_VAULT_DIR``.
``verify_pinned`` re-checks the pin before each use and before removal.

Card: buildlog/cards/H-20261209-smoke-vault-guard-v2.md plus buildlog/cards/H-20261209-smoke-vault-guard-v2-update-b.md.
"""
from __future__ import annotations

import atexit
import ntpath
import os
import posixpath
import shutil
import stat
import sys
import tempfile
from dataclasses import dataclass

VAULT_PREFIX = "sb-smoke-vault-"
# Top-level folders from scripts.config.vault_paths_for; the guard runs before config may load.
VAULT_LAYOUT_DIRS = ("2-atoms", "0-raw")
_ALLOWED_PRELOADED = frozenset({"scripts", "scripts.smoke_vault_guard", "scripts.smoke_test"})


class SmokeVaultRefused(SystemExit):
    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(2)
        self.reason = reason
        self.detail = detail


def _refuse(reason: str, detail: str = "") -> None:
    print(f"SMOKE_VAULT_GUARD: refused {reason} {detail}".rstrip(), file=sys.stderr, flush=True)
    raise SmokeVaultRefused(reason, detail)


@dataclass(frozen=True)
class PinnedVault:
    path: str
    dev: int
    ino: int


def _strip_extended(path: str) -> str:
    if path[:8].upper() == "\\\\?\\UNC\\":
        return "\\\\" + path[8:]
    if path.startswith("\\\\?\\"):
        return path[4:]
    return path


def path_key(path: str, *, nt: bool | None = None) -> str:
    """Comparison key: ``\\\\?\\`` stripped and case folded on Windows only."""
    nt = os.name == "nt" if nt is None else nt
    text = os.fspath(path)
    if nt:
        return ntpath.normpath(_strip_extended(text.replace("/", "\\"))).casefold()
    return posixpath.normpath(text)


def is_strictly_under(child: str, root: str, *, nt: bool | None = None) -> bool:
    nt = os.name == "nt" if nt is None else nt
    sep = "\\" if nt else "/"
    child_parts = [p for p in path_key(child, nt=nt).split(sep) if p]
    root_parts = [p for p in path_key(root, nt=nt).split(sep) if p]
    return len(child_parts) > len(root_parts) and child_parts[: len(root_parts)] == root_parts


def canonical(path: str) -> str:
    text = os.fspath(path)
    if os.name != "nt":
        return os.path.realpath(text)
    return _strip_extended(os.path.realpath(_strip_extended(text)))


def check_temp_root(root: str) -> str:
    real = canonical(root)
    if not os.path.isdir(real):
        _refuse("temp-root-missing", real)
    if os.path.dirname(real) == real:
        _refuse("temp-root-is-filesystem-root", real)
    probe = real
    while True:
        for name in VAULT_LAYOUT_DIRS:
            if os.path.isdir(os.path.join(probe, name)):
                _refuse("temp-root-inside-vault-layout", probe)
        parent = os.path.dirname(probe)
        if parent == probe:
            return real
        probe = parent


def check_vault_path(path: str, temp_root: str) -> str:
    real = canonical(path)
    root = canonical(temp_root)
    if not is_strictly_under(real, root):
        _refuse("vault-not-under-temp-root", real)
    return real


def _pin_of(path: str) -> tuple[int, int]:
    st = os.lstat(path)
    if not stat.S_ISDIR(st.st_mode):
        _refuse("pin-mismatch", path)
    return st.st_dev, st.st_ino


def guard_smoke_vault(
    *,
    environ: dict | None = None,
    modules: dict | None = None,
    temp_root: str | None = None,
    register_cleanup: bool = True,
) -> PinnedVault:
    environ = os.environ if environ is None else environ
    modules = sys.modules if modules is None else modules
    early = sorted(n for n in modules if n.startswith("scripts.") and n not in _ALLOWED_PRELOADED)
    if early:
        _refuse("vault-module-imported-before-guard", early[0])
    if (environ.get("BRAIN_VAULT_DIR") or "").strip():
        _refuse("external-vault-dir", "unset BRAIN_VAULT_DIR; the smoke test makes its own temp vault")
    root = check_temp_root(tempfile.gettempdir() if temp_root is None else temp_root)
    made = tempfile.mkdtemp(prefix=VAULT_PREFIX, dir=root)
    real = check_vault_path(made, root)
    dev, ino = _pin_of(real)
    pin = PinnedVault(real, dev, ino)
    environ["BRAIN_VAULT_DIR"] = real
    print(f"SMOKE_VAULT_GUARD: vault {real}", file=sys.stderr, flush=True)
    if register_cleanup:
        atexit.register(_cleanup_at_exit, pin)
    return pin


def verify_pinned(pin: PinnedVault) -> None:
    try:
        now = _pin_of(pin.path)
    except OSError:
        _refuse("pin-mismatch", pin.path)
    if now != (pin.dev, pin.ino) or path_key(canonical(pin.path)) != path_key(pin.path):
        _refuse("pin-mismatch", pin.path)


def verify_config(pin: PinnedVault, brain_dir: str) -> None:
    if os.fspath(brain_dir) != pin.path:
        _refuse("config-brain-dir-mismatch", os.fspath(brain_dir))
    verify_pinned(pin)


def cleanup(pin: PinnedVault) -> None:
    verify_pinned(pin)
    shutil.rmtree(pin.path, ignore_errors=True)


def _cleanup_at_exit(pin: PinnedVault) -> None:
    try:
        cleanup(pin)
    except SmokeVaultRefused:
        pass
