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


ALLOWLIST_PATH = Path(__file__).resolve().parents[1] / "buildlog" / "loop-allowlist.txt"
VAULT_HEADER = "vault-copy-commands:"
REFUSAL_LOG: list[str] = []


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


def determine_live_vault() -> Path:
    """scripts.config order, ignoring BRAIN_VAULT_DIR: pointer, installed default, repo brain/."""
    from scripts.config import ROOT_DIR, _default_installed_vault, read_persisted_vault_dir

    raw = read_persisted_vault_dir() or _default_installed_vault() or os.path.join(ROOT_DIR, "brain")
    try:
        resolved = Path(raw).expanduser().resolve(strict=True)
    except OSError as exc:
        raise LiveVaultUndetermined("live vault path cannot be determined") from exc
    if not resolved.is_dir():
        raise LiveVaultUndetermined("live vault path cannot be determined")
    return resolved


def _overlaps_live(candidate: Path, live: Path) -> bool:
    import importlib.util

    mod = sys.modules.get("measure_laptop")
    if mod is None:
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location("measure_laptop", root / "tools" / "measure_laptop.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec is not None and spec.loader is not None
        sys.modules["measure_laptop"] = mod
        spec.loader.exec_module(mod)
    return bool(mod.same_path(candidate, live) or mod.path_contains(candidate, live) or mod.path_contains(live, candidate))


def refusal_reason(command: str, env: Mapping[str, str]) -> str | None:
    exact, guarded = parse_allowlist(ALLOWLIST_PATH.read_text(encoding="utf-8"))
    if command not in exact:
        return "not on allowlist"
    if command not in guarded:
        return None
    raw = env.get("BRAIN_VAULT_DIR")
    if raw is None or not str(raw).strip():
        return "BRAIN_VAULT_DIR is unset or empty"
    try:
        live = determine_live_vault()
    except LiveVaultUndetermined:
        return "live vault path cannot be determined"
    try:
        got = Path(str(raw)).expanduser().resolve(strict=True)
    except (OSError, ValueError, RuntimeError):
        return "BRAIN_VAULT_DIR does not resolve to an existing directory"
    if not got.is_dir() or _overlaps_live(got, live):
        return (
            "BRAIN_VAULT_DIR does not resolve to an existing directory"
            if not got.is_dir()
            else "BRAIN_VAULT_DIR is the live vault, inside it, or contains it"
        )
    return None


def _spawn(command: str, env: Mapping[str, str]) -> int:
    import shlex
    import subprocess

    completed = subprocess.run(shlex.split(command), env={str(k): str(v) for k, v in env.items()}, check=False)
    return int(completed.returncode)


def run_command(command: str, *, env: Mapping[str, str] | None = None, records: list[str] | None = None) -> int:
    """Refuse before spawn. The live-vault pointer comes from the process, not BRAIN_VAULT_DIR."""
    current: Mapping[str, str] = os.environ if env is None else env
    try:
        reason = refusal_reason(command, current)
    except Exception:
        reason = "command gate failed closed"
    if reason is None:
        return _spawn(command, current)
    line = f'STATUS BLOCKED "{reason}"'
    REFUSAL_LOG.append(line)
    if records is not None:
        records.append(line)
    print(line, file=sys.stderr)
    return 2
