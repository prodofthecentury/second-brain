"""Lexical vault guard. Accidental misconfiguration only. No new write path."""
import os, subprocess, sys
from pathlib import Path

def refusal_line(code: str) -> str:
    return f"VAULT_GUARD: refused {code}"
def _repo() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _fold(text: str) -> str:
    return text.casefold() if os.name == "nt" or sys.platform == "darwin" else text  # mut:casefold
def _key(path: str) -> str:
    return _fold(os.path.normcase(os.path.normpath(os.path.abspath(os.path.expanduser(path.strip())))))
def _rel(left: str, right: str) -> str:
    a, b = _key(left), _key(right)
    if a == b: return "equal"
    try: common = _fold(os.path.normcase(os.path.commonpath([a, b])))
    except ValueError: return "distinct"
    return "inside" if common == b else "contains" if common == a else "distinct"
def _hits(left: str, right: str) -> bool:
    return _rel(left, right) != "distinct"  # mut:hits
def read_pointer_text() -> str | None:
    override = (os.environ.get("BRAIN_SECURITY_STATE_DIR") or "").strip()
    if override: base = os.path.abspath(os.path.expanduser(override))
    elif os.name == "nt":
        base = os.path.join(os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local"), "SecondBrain", "security")
    else:
        base = os.path.join(os.path.expanduser(os.environ.get("XDG_STATE_HOME") or str(Path.home() / ".local" / "state")), "SecondBrain", "security")
    target = os.path.join(base, "vault-path.txt")
    try: raw = Path(target).read_text(encoding="utf-8") if os.path.isfile(target) else ""
    except (OSError, UnicodeError): return None
    cleaned = raw.strip()
    if not cleaned or any(ch in cleaned for ch in "\n\r\x00"): return None
    return os.path.abspath(os.path.expanduser(cleaned))
def _installed() -> str:
    if os.name == "nt":
        return str(Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "SecondBrain" / "brain")
    if sys.platform == "darwin":
        return str(Path.home() / "Library" / "Application Support" / "SecondBrain" / "brain")
    return str(Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share").expanduser() / "second-brain" / "brain")
def _main_root(repo: str) -> str | None:
    try: proc = subprocess.run(["git", "-C", repo, "rev-parse", "--git-common-dir"], capture_output=True, text=True, timeout=5, check=False)
    except (OSError, subprocess.TimeoutExpired): return None  # mut:git
    common = (proc.stdout or "").strip()
    if proc.returncode != 0 or not common: return None
    common = os.path.abspath(common if os.path.isabs(common) else os.path.join(repo, common))
    main = os.path.dirname(common)
    if os.path.basename(os.path.normpath(common)) != ".git" or _key(main) == _key(repo): return None
    return main
def _sensitive(repo: str) -> list[str]:
    found = [_installed(), repo]
    live = read_pointer_text()
    if live: found.append(live)  # mut:live_temp
    home = (os.environ.get("HOME") or os.environ.get("USERPROFILE") or "").strip()
    if home: found.append(home)
    main = _main_root(repo)
    if main: found.append(main)
    return found
def tempfile_gettempdir() -> str:
    import tempfile
    return tempfile.gettempdir()
def _temp_ok(raw: str, repo: str) -> str | None:
    text = (raw or "").strip()
    if not text or not os.path.isabs(os.path.expanduser(text)): return None  # mut:temp_relative
    if any(_hits(text, item) for item in _sensitive(repo)): return None  # mut:temp_sensitive
    expanded = os.path.abspath(os.path.expanduser(text))
    try:
        if not os.path.isdir(expanded): return None  # mut:temp_missing
    except OSError: return None
    return _key(expanded)
def _narrow(repo: str) -> str | None:
    raws = [tempfile_gettempdir()]
    for key in ("RUNNER_TEMP", "TMPDIR", "TEMP", "TMP"):
        value = (os.environ.get(key) or "").strip()
        if value: raws.append(value)  # mut:env_temp
    roots = [item for item in (_temp_ok(raw, repo) for raw in raws) if item]
    if not roots: return None  # mut:no_root
    deepest = max(roots, key=len)
    for other in roots:
        if _rel(deepest, other) not in {"equal", "inside"}: return None  # mut:narrow
    return deepest
def vault_refusal(repo: str | None = None, *, require_temp: bool) -> str | None:
    root = repo or _repo()
    raw = (os.environ.get("BRAIN_VAULT_DIR") or "").strip()
    if not raw: return "unset"  # mut:unset
    live = read_pointer_text()
    rel = _rel(raw, live) if live else "distinct"
    if rel == "equal": return "equals_live_vault"  # mut:equals_live
    if rel == "inside": return "inside_live_vault"  # mut:inside_live
    if rel == "contains": return "contains_live_vault"  # mut:contains_live
    if _hits(raw, _installed()): return "installed_default"  # mut:installed
    if _hits(raw, root): return "repo_root"  # mut:repo
    main = _main_root(root)
    if main and _hits(raw, main): return "main_checkout"  # mut:main_brain
    home = (os.environ.get("HOME") or os.environ.get("USERPROFILE") or "").strip()
    if home and _hits(raw, home): return "home"  # mut:home_vault
    if require_temp:
        narrow = _narrow(root)
        if narrow is None or _rel(raw, narrow) != "inside": return "not_temp"  # mut:not_temp
    return None
def enforce_smoke_vault_guard() -> None:
    code = vault_refusal(require_temp=True)
    if code:
        sys.stdout.write(refusal_line(code) + "\n")
        raise SystemExit(2)  # mut:smoke_exit

def enforce_speed_benchmark_vault() -> None:
    """Unset becomes a private temp dir. Tokens go to stderr. Does not write the live vault."""
    enforce_speed_benchmark_vault.calls += 1
    sys.stderr.write(f"VAULT_GUARD calls {enforce_speed_benchmark_vault.calls}\n")
    if (os.environ.get("BRAIN_VAULT_DIR") or "").strip():
        code = vault_refusal(require_temp=True)
        if code:
            sys.stderr.write(refusal_line(code) + "\n")
            raise SystemExit(2)
        return
    import atexit, shutil, signal, tempfile
    path = tempfile.mkdtemp(prefix="sb-speed-vault-")
    os.environ["BRAIN_VAULT_DIR"] = path
    def _drop() -> None:
        shutil.rmtree(path, ignore_errors=True)
    atexit.register(_drop)
    signal.signal(signal.SIGTERM, lambda signum, _frame: (_drop(), os._exit(128 + signum)))
    sys.stderr.write("VAULT_GUARD: auto_temp_vault\n")

enforce_speed_benchmark_vault.calls = 0
