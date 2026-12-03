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
CHILD_MISMATCH = "BRAIN_VAULT_DIR child resolve differs from the checked realpath"
COMPONENT_WS = "BRAIN_VAULT_DIR has whitespace in a path component"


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
    """Default vault-path.txt under Path.home(), matching scripts.config when no env override is set."""
    home = Path.home()
    if os.name == "nt":
        return home / "AppData" / "Local" / "SecondBrain" / "security" / "vault-path.txt"
    return home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt"


def _home_candidates() -> list[Path]:
    """Real account home plus HOME and USERPROFILE, so a decoy home cannot hide the other."""
    found: list[Path] = []
    try:
        import pwd

        found.append(Path(pwd.getpwuid(os.getuid()).pw_dir))
    except (ImportError, KeyError, OSError, AttributeError):
        pass
    for key in ("HOME", "USERPROFILE"):
        value = (os.environ.get(key) or "").strip()
        if value:
            found.append(Path(value).expanduser())
    try:
        found.append(Path.home())
    except (OSError, RuntimeError):
        pass
    return found


def _pointer_candidates() -> list[Path]:
    """Every vault-path.txt the process or the defaults could mean, including scripts.config's."""
    from scripts.config import vault_path_config_file

    found: list[Path] = []
    for home in _home_candidates():
        found.append(home / ".local" / "state" / "SecondBrain" / "security" / "vault-path.txt")
        found.append(home / "AppData" / "Local" / "SecondBrain" / "security" / "vault-path.txt")
    for key, suffix in (
        ("BRAIN_SECURITY_STATE_DIR", Path("vault-path.txt")),
        ("XDG_STATE_HOME", Path("SecondBrain") / "security" / "vault-path.txt"),
        ("LOCALAPPDATA", Path("SecondBrain") / "security" / "vault-path.txt"),
    ):
        value = (os.environ.get(key) or "").strip()
        if value:
            found.append(Path(value).expanduser() / suffix)
    try:
        found.append(Path(vault_path_config_file()))
    except (OSError, RuntimeError, ValueError):
        raise LiveVaultUndetermined("config pointer failed") from None
    unique: list[Path] = []
    seen: set[str] = set()
    for path in found:
        key = os.path.normcase(str(path))
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def _default_brain_dirs() -> list[Path]:
    from scripts.config import ROOT_DIR

    found = [Path(ROOT_DIR) / "brain"]
    for home in _home_candidates():
        found.append(home / ".local" / "share" / "second-brain" / "brain")
        found.append(home / "AppData" / "Local" / "SecondBrain" / "brain")
        found.append(home / "Library" / "Application Support" / "SecondBrain" / "brain")
    for key, suffix in (
        ("XDG_DATA_HOME", Path("second-brain") / "brain"),
        ("LOCALAPPDATA", Path("SecondBrain") / "brain"),
    ):
        value = (os.environ.get(key) or "").strip()
        if value:
            found.append(Path(value).expanduser() / suffix)
    return found


def candidate_live_vaults() -> list[Path]:
    """Every resolvable live-vault candidate. An existing unreadable pointer refuses."""
    from scripts.config import read_persisted_vault_dir

    found: list[Path] = []
    for pointer in _pointer_candidates():
        if not os.path.lexists(pointer):
            continue
        raw = read_persisted_vault_dir(pointer)
        if not raw:
            raise LiveVaultUndetermined("pointer exists but cannot be read")
        try:
            resolved = Path(raw).expanduser().resolve(strict=True)
        except OSError:
            continue
        if resolved.is_dir():
            found.append(resolved)
    for path in _default_brain_dirs():
        try:
            resolved = path.expanduser().resolve(strict=True)
        except OSError:
            continue
        if resolved.is_dir():
            found.append(resolved)
    if not found:
        raise LiveVaultUndetermined("live vault path cannot be determined")
    return found


def _raw_components(text: str) -> list[str]:
    parts: list[str] = []
    for part in text.replace("\\", "/").split("/"):
        if part in ("", "."):
            continue
        parts.append(part)
    return parts


def _bad_component(text: str) -> bool:
    """True when any component has leading or trailing Unicode whitespace."""
    return any(part != part.strip() for part in _raw_components(text))


def _same_identity(left: Path, right: Path) -> bool:
    try:
        if os.path.samefile(left, right):
            return True
    except OSError:
        pass
    try:
        a = os.stat(left, follow_symlinks=True)
        b = os.stat(right, follow_symlinks=True)
    except OSError:
        return False
    return (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)


def _ancestors(path: Path) -> list[Path]:
    found = [path]
    current = path
    while True:
        parent = current.parent
        if parent == current:
            break
        found.append(parent)
        current = parent
    return found


def _overlaps_identity(copy: Path, other: Path) -> bool:
    """Same directory, copy inside other, or other inside copy. Shared parents such as / do not count."""
    if _same_identity(copy, other):
        return True
    for ancestor in _ancestors(copy)[1:]:
        if _same_identity(ancestor, other):
            return True
    for ancestor in _ancestors(other)[1:]:
        if _same_identity(ancestor, copy):
            return True
    return False


def _child_accepts(checked: str, env: Mapping[str, str]) -> bool:
    """The child re-reads BRAIN_VAULT_DIR the way scripts.config strips it, then resolves."""
    import subprocess

    script = (
        "import os, sys\n"
        "from pathlib import Path\n"
        "raw = os.environ.get('BRAIN_VAULT_DIR', '')\n"
        "try:\n"
        "    got = str(Path(raw.strip()).expanduser().resolve(strict=True))\n"
        "except Exception:\n"
        "    sys.exit(3)\n"
        "sys.stdout.write(got)\n"
    )
    child_env = {str(key): str(value) for key, value in env.items()}
    child_env["BRAIN_VAULT_DIR"] = checked
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(ROOT),
        env=child_env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return False
    try:
        return os.path.samefile(proc.stdout, checked)
    except OSError:
        return os.path.normcase(proc.stdout) == os.path.normcase(checked)


def _without_extended_prefix(text: str) -> str:
    """Drop a Windows \\\\?\\ or \\\\?\\UNC\\ prefix so the path can be opened."""
    if text.startswith("\\\\?\\UNC\\"):
        return "\\\\" + text[8:]
    if text.startswith("\\\\?\\"):
        return text[4:]
    return text


def refusal_reason(command: str, env: Mapping[str, str]) -> tuple[str | None, str | None]:
    """Return (reason, checked realpath). reason None means the command may run."""
    exact, guarded = parse_allowlist(ALLOWLIST_PATH.read_text(encoding="utf-8"))
    if command not in exact:
        return "not on allowlist", None
    if command not in guarded:
        return None, None
    raw = env.get("BRAIN_VAULT_DIR")
    if raw is None or not str(raw).strip():
        return "BRAIN_VAULT_DIR is unset or empty", None
    text = str(raw)
    if text != text.strip() or _bad_component(text):
        return COMPONENT_WS, None
    try:
        lives = candidate_live_vaults()
    except LiveVaultUndetermined:
        return "live vault path cannot be determined", None
    try:
        got = Path(_without_extended_prefix(text)).expanduser().resolve(strict=True)
    except (OSError, ValueError, RuntimeError):
        return "BRAIN_VAULT_DIR does not resolve to an existing directory", None
    if not got.is_dir():
        return "BRAIN_VAULT_DIR does not resolve to an existing directory", None
    if _bad_component(str(got)):
        return COMPONENT_WS, None
    opened = [got]
    raw_path = Path(text)
    if raw_path.exists():
        opened.append(raw_path)
    if _overlaps_identity(got, ROOT) or any(_overlaps_identity(item, ROOT) for item in opened):
        return "BRAIN_VAULT_DIR is the repo, inside it, or contains it", None
    if any(_overlaps_identity(item, live) for item in opened for live in lives):
        return "BRAIN_VAULT_DIR is the live vault, inside it, or contains it", None
    checked = str(got)
    if not _child_accepts(checked, env):
        return CHILD_MISMATCH, None
    return None, checked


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
