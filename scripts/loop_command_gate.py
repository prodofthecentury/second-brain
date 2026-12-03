# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Exact-command gate. A refusal prints STATUS BLOCKED and returns 2 before spawn."""

from __future__ import annotations

import os
from pathlib import Path
import sys
from typing import Mapping


ROOT = Path(__file__).resolve().parents[1]
ALLOWLIST_PATH = ROOT / "buildlog" / "loop-allowlist.txt"
VAULT_HEADER = "vault-copy-commands:"
DISTILL = "python scripts/cognitive_distiller.py distill --json"
REFUSAL_LOG: list[str] = []
_EDGE = " \t\r\n\v\f"


class LiveVaultUndetermined(Exception):
    pass


def parse_allowlist(text: str) -> tuple[frozenset[str], frozenset[str]]:
    """Exact commands, then the vault-copy subset. Placeholders and wildcards are dropped."""
    exact: set[str] = set()
    guarded: set[str] = set()
    vault_mode = False
    for line in text.splitlines():
        if line.startswith(VAULT_HEADER):
            vault_mode = True
            continue
        if vault_mode and line.strip() and not line[:1].isspace():
            vault_mode = False
        if not line.startswith("    "):
            continue
        cmd = line.strip().split("  ", 1)[0].strip()
        if not (cmd.startswith(("python ", "ollama "))) or any(ch in cmd for ch in "<>*?"):
            continue
        exact.add(cmd)
        if vault_mode:
            guarded.add(cmd)
    return frozenset(exact), frozenset(guarded)


def live_vault_pointer_file() -> Path:
    """vault-path.txt at the platform default. Ignores BRAIN_SECURITY_STATE_DIR, XDG_DATA_HOME and LOCALAPPDATA."""
    home = Path.home()
    if os.name == "nt":
        return home / "AppData" / "Local" / "SecondBrain" / "security" / "vault-path.txt"
    return home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt"


def _installed_vault_without_env() -> str | None:
    """Same installed-vault rule as scripts.config, without XDG_DATA_HOME or LOCALAPPDATA."""
    from scripts.config import ROOT_DIR

    if (Path(ROOT_DIR) / "pyproject.toml").exists():
        return None
    home = Path.home()
    if os.name == "nt":
        return str(home / "AppData" / "Local" / "SecondBrain" / "brain")
    if sys.platform == "darwin":
        return str(home / "Library" / "Application Support" / "SecondBrain" / "brain")
    return str(home / ".local" / "share" / "second-brain" / "brain")


def determine_live_vault() -> Path:
    """Live vault from the default pointer, else the installed default, else repo brain/.

    If vault-path.txt exists but scripts.config.read_persisted_vault_dir returns None,
    refuse. Do not fall back to the installed default or repo brain/.
    """
    from scripts.config import ROOT_DIR, read_persisted_vault_dir

    pointer = live_vault_pointer_file()
    if os.path.lexists(pointer):
        raw = read_persisted_vault_dir(pointer)
        if not raw:
            raise LiveVaultUndetermined("pointer exists but cannot be read")
    else:
        raw = _installed_vault_without_env() or os.path.join(ROOT_DIR, "brain")
    try:
        resolved = Path(raw).expanduser().resolve(strict=True)
    except OSError as exc:
        raise LiveVaultUndetermined("live vault path cannot be determined") from exc
    if not resolved.is_dir():
        raise LiveVaultUndetermined("live vault path cannot be determined")
    return resolved


def _without_extended_prefix(text: str) -> str:
    """Drop a Windows \\\\?\\ prefix so it compares as the same path."""
    if os.name != "nt":
        return text
    if text.startswith("\\\\?\\UNC\\"):
        return "\\\\" + text[8:]
    if text.startswith("\\\\?\\"):
        return text[4:]
    return text


def _relation():
    import importlib.util

    mod = sys.modules.get("measure_laptop")
    if mod is None:
        spec = importlib.util.spec_from_file_location("measure_laptop", ROOT / "tools" / "measure_laptop.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec is not None and spec.loader is not None
        sys.modules["measure_laptop"] = mod
        spec.loader.exec_module(mod)
    return mod


def _overlaps(candidate: Path, other: Path) -> bool:
    mod = _relation()
    return bool(mod.same_path(candidate, other) or mod.path_contains(candidate, other) or mod.path_contains(other, candidate))


def refusal_reason(command: str, env: Mapping[str, str]) -> tuple[str | None, str | None]:
    """Return (reason, checked realpath). reason None means the command may run."""
    exact, guarded = parse_allowlist(ALLOWLIST_PATH.read_text(encoding="utf-8"))
    if command not in exact:
        return "not on allowlist", None
    if command not in guarded:
        return None, None
    raw = env.get("BRAIN_VAULT_DIR")
    if raw is None or not str(raw).strip(_EDGE):
        return "BRAIN_VAULT_DIR is unset or empty", None
    text = str(raw)
    if text[:1] in _EDGE or text[-1:] in _EDGE:
        return "BRAIN_VAULT_DIR has leading or trailing whitespace", None
    try:
        live = determine_live_vault()
    except LiveVaultUndetermined:
        return "live vault path cannot be determined", None
    try:
        got = Path(_without_extended_prefix(text)).expanduser().resolve(strict=True)
    except (OSError, ValueError, RuntimeError):
        return "BRAIN_VAULT_DIR does not resolve to an existing directory", None
    if not got.is_dir():
        return "BRAIN_VAULT_DIR does not resolve to an existing directory", None
    if _overlaps(got, live):
        return "BRAIN_VAULT_DIR is the live vault, inside it, or contains it", None
    if _overlaps(got, ROOT):
        return "BRAIN_VAULT_DIR is the repo, inside it, or contains it", None
    return None, str(got)


def _spawn(command: str, env: Mapping[str, str]) -> int:
    import shlex
    import subprocess

    if command == DISTILL:
        argv = [sys.executable, str((ROOT / "scripts" / "cognitive_distiller.py").resolve()), "distill", "--json"]
        cwd: str | None = str(ROOT)
    else:
        argv = shlex.split(command)
        cwd = None
    completed = subprocess.run(argv, cwd=cwd, env={str(k): str(v) for k, v in env.items()}, check=False)
    return int(completed.returncode)


def run_command(command: str, *, env: Mapping[str, str] | None = None, records: list[str] | None = None) -> int:
    """Refuse before spawn. The child receives the checked realpath, not the raw env string."""
    current: Mapping[str, str] = os.environ if env is None else env
    try:
        reason, checked = refusal_reason(command, current)
    except Exception:
        reason, checked = "command gate failed closed", None
    if reason is None:
        child = {str(key): str(value) for key, value in current.items()}
        if checked is not None:
            child["BRAIN_VAULT_DIR"] = checked
        return _spawn(command, child)
    line = f'STATUS BLOCKED "{reason}"'
    REFUSAL_LOG.append(line)
    if records is not None:
        records.append(line)
    print(line, file=sys.stderr)
    return 2
