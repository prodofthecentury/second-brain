# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""
Shared configuration and path utilities for all Second Brain scripts.
Import this in any script to get consistent paths and settings.
"""

import os
import datetime
import hashlib
import json
from pathlib import Path
import stat
import sys

# ─── Root Paths ──────────────────────────────────────────────────────────────
SCRIPTS_DIR  = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR     = os.path.dirname(SCRIPTS_DIR)


_WINDOWS_RESERVED_STEMS = frozenset({
    "con", "prn", "aux", "nul",
    *(f"com{i}" for i in range(1, 10)),
    *(f"lpt{i}" for i in range(1, 10)),
})


def _is_reparse_or_link(path: str) -> bool:
    """Return True if path itself (without following) is a symlink, junction, or reparse point."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    if os.name == "nt" and (getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        return True
    return False


# Real macOS directories. Anything else that is a symlink is planted.
_PLATFORM_PATH_ALIASES = {
    "/var": "/private/var",
    "/tmp": "/private/tmp",
    "/etc": "/private/etc",
}


def _is_platform_path_alias(path: str) -> bool:
    """True only for the real macOS /var, /tmp, and /etc symlinks onto /private.

    The path must be that directory itself, and its resolved target must be the
    matching /private directory. A planted symlink, a different target, or a
    link underneath the alias stays untrusted.
    """
    if sys.platform != "darwin":
        return False
    norm = os.path.normpath(os.path.abspath(path))
    expected = _PLATFORM_PATH_ALIASES.get(norm)
    if expected is None:
        return False
    try:
        return os.path.realpath(norm) == expected
    except OSError:
        return False


def is_untrusted_reparse_or_link(path: str) -> bool:
    """True when path is a symlink or reparse point that is not a real macOS alias."""
    if not _is_reparse_or_link(path):
        return False
    return not _is_platform_path_alias(path)


def path_has_untrusted_link(path: str) -> bool:
    """True when path or any ancestor is a planted symlink or reparse point."""
    current = os.path.abspath(path)
    seen: set[str] = set()
    while current and current not in seen:
        seen.add(current)
        if is_untrusted_reparse_or_link(current):
            return True
        parent = os.path.dirname(current)
        if parent == current:
            return False
        current = parent
    return False


def resolved_vault_path(path: str | os.PathLike[str]) -> str:
    """Vault identity after macOS alias resolution and Windows 8.3 expansion.

    realpath folds /var, /tmp, and /etc onto /private on macOS and expands 8.3
    short names on Windows. normcase folds volume-letter case so the two
    spellings compare as one path.
    """
    return os.path.normcase(os.path.realpath(os.path.abspath(os.path.expanduser(str(path)))))


def same_resolved_vault_path(left: str | os.PathLike[str], right: str | os.PathLike[str]) -> bool:
    """True when two vault paths name the same directory after resolution."""
    return resolved_vault_path(left) == resolved_vault_path(right)


def resolved_path_is_inside(path: str | os.PathLike[str], parent: str | os.PathLike[str]) -> bool:
    """True when ``path`` resolves to ``parent`` or to something inside it.

    Both sides are resolved, so a symlink and its target compare as one
    directory. Fail closed when either path cannot be resolved.
    """
    try:
        child = resolved_vault_path(path)
        root = resolved_vault_path(parent)
    except OSError:
        return True
    if child == root:
        return True
    return child.startswith(root.rstrip("\\/") + os.sep)


def _component_is_atom_store(path: str) -> bool:
    return os.path.normcase(os.path.basename(os.path.normpath(path))) == os.path.normcase("2-atoms")


def path_names_atom_store(path: str | os.PathLike[str]) -> bool:
    """True when ``path`` is the owner atom directory or lies inside one.

    The lexical path counts, and so does the resolved target when the path
    exists. Passing the atoms directory as ``brain_dir`` is this case.
    """
    try:
        lexical = os.path.abspath(os.path.expanduser(str(path)))
    except (OSError, ValueError):
        return True
    current = lexical
    seen: set[str] = set()
    while current and current not in seen:
        seen.add(current)
        if _component_is_atom_store(current):
            return True
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    try:
        if os.path.lexists(lexical) and _component_is_atom_store(os.path.realpath(lexical)):
            return True
    except OSError:
        return True
    return False


def agent_memory_dir(brain_dir: str | os.PathLike[str]) -> str | None:
    """Return ``<brain>/7-agent/memory`` when a write there cannot touch owner atoms.

    Returns None, and creates nothing, when ``brain_dir`` is the atom directory,
    when ``7-agent`` or ``memory`` is a planted symlink, or when that memory
    directory and ``2-atoms`` resolve to the same place.
    """
    if brain_dir is None:
        return None
    raw = str(brain_dir)
    if not raw.strip() or "\x00" in raw:
        return None
    try:
        brain = os.path.abspath(os.path.expanduser(raw))
    except (OSError, ValueError):
        return None
    if path_names_atom_store(brain) or path_has_untrusted_link(brain):
        return None
    memory = os.path.join(brain, "7-agent", "memory")
    atoms = os.path.join(brain, "2-atoms")
    if path_has_untrusted_link(memory):
        return None
    if resolved_path_is_inside(memory, atoms) or resolved_path_is_inside(atoms, memory):
        return None
    return memory


def _default_installed_vault() -> str | None:
    """Keep wheel-installed user data outside the immutable Python package."""
    if (Path(ROOT_DIR) / "pyproject.toml").exists():
        return None  # editable checkout: preserve the repository's brain/ path
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return str(Path(base) / "SecondBrain" / "brain")
    if sys.platform == "darwin":
        return str(Path.home() / "Library" / "Application Support" / "SecondBrain" / "brain")
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return str(Path(base) / "second-brain" / "brain")


def security_state_dir() -> Path:
    """Return the user-scoped SecondBrain security state directory."""
    override = (os.environ.get("BRAIN_SECURITY_STATE_DIR") or "").strip()
    if override:
        return Path(os.path.abspath(str(Path(override).expanduser())))
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        return base / "SecondBrain" / "security"
    base = Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local" / "state")).expanduser()
    return base / "SecondBrain" / "security"


def vault_path_config_file() -> Path:
    """Return the path to the persisted Desktop/CLI vault pointer file."""
    return security_state_dir() / "vault-path.txt"


def api_port_file() -> Path:
    """Return the path to the live loopback Memory API port discovery file."""
    override = (os.environ.get("BRAIN_API_PORT_FILE") or "").strip()
    if override:
        return Path(os.path.abspath(str(Path(override).expanduser())))
    return security_state_dir() / "api-port"


def read_persisted_vault_dir(path: str | Path | None = None) -> str | None:
    """Safely read and validate a single-line vault directory pointer from vault-path.txt."""
    target = (
        Path(os.path.abspath(str(Path(path).expanduser())))
        if path is not None
        else vault_path_config_file()
    )
    target_str = str(target)
    parent_str = str(target.parent)
    try:
        if not os.path.lexists(target_str) or not os.path.lexists(parent_str):
            return None
        if _is_reparse_or_link(target_str) or path_has_untrusted_link(parent_str):
            return None
        parent_st = os.lstat(parent_str)
        if not stat.S_ISDIR(parent_st.st_mode):
            return None
        st = os.lstat(target_str)
        if not stat.S_ISREG(st.st_mode) or st.st_size <= 0 or st.st_size > 4096:
            return None
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        fd = os.open(target_str, flags)
        try:
            fstat = os.fstat(fd)
            if not stat.S_ISREG(fstat.st_mode) or fstat.st_size > 4096:
                return None
            raw_bytes = os.read(fd, 4097)
        finally:
            os.close(fd)
    except OSError:
        return None
    if len(raw_bytes) > 4096:
        return None
    try:
        raw_text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if "\x00" in raw_text:
        return None
    cleaned = raw_text.strip()
    if not cleaned or "\r" in cleaned or "\n" in cleaned:
        return None
    resolved = os.path.abspath(os.path.expanduser(cleaned))
    if path_has_untrusted_link(resolved):
        return None
    if os.path.lexists(resolved) and not os.path.isdir(resolved):
        return None
    return resolved


def resolve_active_brain_dir() -> str:
    """Resolve the active vault directory across CLI, MCP, Dashboard, and Desktop."""
    env_vault = (os.environ.get("BRAIN_VAULT_DIR") or "").strip()
    if env_vault:
        return os.path.abspath(os.path.expanduser(env_vault))
    persisted = read_persisted_vault_dir()
    if persisted:
        return persisted
    installed = _default_installed_vault()
    if installed:
        return os.path.abspath(installed)
    return os.path.abspath(os.path.join(ROOT_DIR, "brain"))


def vault_paths_for(brain_dir: str | None = None) -> dict[str, str]:
    """Return all derived vault directory and sidecar file paths for a vault root."""
    b = os.path.abspath(brain_dir) if brain_dir and str(brain_dir).strip() else resolve_active_brain_dir()
    raw_dir = os.path.join(b, "0-raw")
    sidecar_dir = os.path.join(b, ".sidecar")
    return {
        "brain_dir": b,
        "raw_dir": raw_dir,
        "inbox_dir": os.path.join(raw_dir, "inbox"),
        "desk_dir": os.path.join(b, "1-desk"),
        "atoms_dir": os.path.join(b, "2-atoms"),
        "threads_dir": os.path.join(b, "3-threads"),
        "experiences_dir": os.path.join(b, "4-experiences"),
        "playbooks_dir": os.path.join(b, "5-playbooks"),
        "skills_dir": os.path.join(b, "6-skills"),
        "sources_dir": os.path.join(b, "sources"),
        "briefings_dir": os.path.join(b, "briefings"),
        "notes_dir": os.path.join(b, "notes"),
        "note_snapshots_dir": os.path.join(raw_dir, "note-snapshots"),
        "chroma_path": os.path.join(b, ".chroma"),
        "sidecar_dir": sidecar_dir,
        "lexical_index_path": os.path.join(sidecar_dir, "lexical.sqlite3"),
        "notes_index_path": os.path.join(sidecar_dir, "notes.sqlite3"),
        "telemetry_db_path": os.path.join(sidecar_dir, "telemetry.sqlite3"),
    }


BRAIN_DIR    = resolve_active_brain_dir()

# ─── Vault Folders ───────────────────────────────────────────────────────────
RAW_DIR      = os.path.join(BRAIN_DIR, "0-raw")
INBOX_DIR    = os.path.join(RAW_DIR, "inbox")
DESK_DIR     = os.path.join(BRAIN_DIR, "1-desk")
ATOMS_DIR    = os.path.join(BRAIN_DIR, "2-atoms")
THREADS_DIR  = os.path.join(BRAIN_DIR, "3-threads")
EXPERIENCES_DIR = os.path.join(BRAIN_DIR, "4-experiences")
PLAYBOOKS_DIR = os.path.join(BRAIN_DIR, "5-playbooks")
SKILLS_DIR   = os.path.join(BRAIN_DIR, "6-skills")
SOURCES_DIR  = os.path.join(BRAIN_DIR, "sources")
BRIEFINGS_DIR= os.path.join(BRAIN_DIR, "briefings")
# Owner knowledge base: zero-friction, immediately searchable, never treated as verified claims.
NOTES_DIR    = os.path.join(BRAIN_DIR, "notes")
# Immutable note snapshots used as evidence sources for one-click verified atoms.
NOTE_SNAPSHOTS_DIR = os.path.join(RAW_DIR, "note-snapshots")

# ─── Special Files ───────────────────────────────────────────────────────────
READING_LIST = os.path.join(RAW_DIR, "reading-list.md")
HOUSE_RULES  = os.path.join(BRAIN_DIR, "house-rules.md")
CHROMA_PATH  = os.path.join(BRAIN_DIR, ".chroma")
SIDECAR_DIR  = os.path.join(BRAIN_DIR, ".sidecar")
LEXICAL_INDEX_PATH = os.path.join(SIDECAR_DIR, "lexical.sqlite3")
NOTES_INDEX_PATH   = os.path.join(SIDECAR_DIR, "notes.sqlite3")
TELEMETRY_DB_PATH  = os.path.join(SIDECAR_DIR, "telemetry.sqlite3")
ARCHIVE_MANIFEST = os.path.join(RAW_DIR, "archive", "manifest.jsonl")

# ─── Archive ─────────────────────────────────────────────────────────────────
def archive_dir():
    """Returns the current month's archive directory, creating it if needed."""
    path = os.path.join(RAW_DIR, "archive", datetime.datetime.now().strftime("%Y-%m"))
    os.makedirs(path, exist_ok=True)
    return path

# ─── Models ──────────────────────────────────────────────────────────────────
GEN_MODEL    = os.environ.get("BRAIN_GEN_MODEL",   "llama3.2:3b")
EMBED_MODEL  = os.environ.get("BRAIN_EMBED_MODEL", "nomic-embed-text")
VISION_MODEL = os.environ.get("BRAIN_VISION_MODEL","llava")
WHISPER_SIZE = os.environ.get("BRAIN_WHISPER_SIZE","base")   # tiny/base/small/medium/large

# ─── Supported File Types ────────────────────────────────────────────────────
AUDIO_EXTS   = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm"}
IMAGE_EXTS   = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
TEXT_EXTS    = {".md", ".txt"}
# Deterministic, model-free local document extractors (scripts/doc_extractors.py).
DOC_EXTS     = {".pdf", ".docx", ".epub", ".html", ".htm", ".csv", ".tsv"}
VAULT_README = "README.md"

# ─── Helpers ─────────────────────────────────────────────────────────────────
def ensure_dirs(brain_dir: str | None = None):
    """Create all vault directories if they don't exist."""
    if brain_dir is not None:
        vp = vault_paths_for(brain_dir)
        for d in (
            vp["raw_dir"],
            vp["inbox_dir"],
            vp["desk_dir"],
            vp["atoms_dir"],
            vp["threads_dir"],
            vp["experiences_dir"],
            vp["playbooks_dir"],
            vp["skills_dir"],
            vp["sources_dir"],
            vp["briefings_dir"],
            vp["notes_dir"],
            vp["note_snapshots_dir"],
            vp["chroma_path"],
            vp["sidecar_dir"],
            os.path.join(vp["raw_dir"], "archive"),
        ):
            os.makedirs(d, exist_ok=True)
        return
    for d in [RAW_DIR, INBOX_DIR, DESK_DIR, ATOMS_DIR, THREADS_DIR, EXPERIENCES_DIR, PLAYBOOKS_DIR, SKILLS_DIR, SOURCES_DIR, BRIEFINGS_DIR, NOTES_DIR, NOTE_SNAPSHOTS_DIR, CHROMA_PATH, SIDECAR_DIR]:
        os.makedirs(d, exist_ok=True)
    os.makedirs(os.path.dirname(ARCHIVE_MANIFEST), exist_ok=True)

def vault_relative_path(path: str, brain_dir: str | None = None) -> str:
    """Return a brain-relative path when possible, otherwise an absolute path."""
    absolute = os.path.abspath(path)
    brain = os.path.abspath(brain_dir if brain_dir is not None else BRAIN_DIR)
    try:
        if os.path.normcase(os.path.commonpath([brain, absolute])) == os.path.normcase(brain):
            return os.path.relpath(absolute, brain).replace("\\", "/")
    except ValueError:
        pass
    return absolute

def build_archive_manifest_entry(
    original_path: str,
    archived_path: str,
    source_filename: str,
    generated_atoms: list[str],
    processed_at: str | None = None,
    origin: str = "user_local",
    source_sha256: str | None = None,
    archived_sha256: str | None = None,
    brain_dir: str | None = None,
) -> dict:
    """Build an auditable manifest entry for one archived source capture."""
    return {
        "schema_version": 2,
        "processed_at": processed_at or datetime.datetime.now().isoformat(timespec="seconds"),
        "source_filename": os.path.basename(source_filename),
        "original_path": vault_relative_path(original_path, brain_dir=brain_dir),
        "archived_path": vault_relative_path(archived_path, brain_dir=brain_dir),
        "origin": origin,
        "source_sha256": source_sha256 or file_sha256(original_path),
        "archived_sha256": archived_sha256 or file_sha256(archived_path),
        "generated_atoms": list(generated_atoms or []),
    }


def file_sha256(path: str) -> str | None:
    """Return a stable hash for one evidence file without treating a missing file as valid evidence."""
    try:
        with open(path, "rb") as file:
            digest = hashlib.sha256()
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        return None
    return digest.hexdigest()

def append_archive_manifest_entry(entry: dict, manifest_path: str = ARCHIVE_MANIFEST):
    """Append one JSONL archive manifest entry safely with O_APPEND + fsync."""
    abs_manifest = os.path.abspath(manifest_path)
    parent_dir = os.path.dirname(abs_manifest)
    os.makedirs(parent_dir, exist_ok=True)
    if _is_reparse_or_link(parent_dir) or (os.path.lexists(abs_manifest) and _is_reparse_or_link(abs_manifest)):
        raise PermissionError(f"Refusing to append archive manifest through symlink or reparse point: {abs_manifest}")
    payload = (json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    fd = os.open(abs_manifest, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0), 0o600)
    try:
        if os.write(fd, payload) != len(payload):
            raise OSError("Incomplete archive manifest append.")
        os.fsync(fd)
    finally:
        os.close(fd)

def normalize_markdown_filename(value: str) -> str:
    """Return a markdown filename, preserving the caller's basename."""
    filename = str(value or "").strip()
    if not filename:
        return ""
    if not filename.lower().endswith(".md"):
        filename += ".md"
    return filename

def resolve_under(base_dir: str, relative_path: str, must_exist: bool = True) -> str | None:
    """Resolve a relative path under a base directory, or return None."""
    if not relative_path:
        return None

    raw = str(relative_path).strip()
    if not raw or ":" in raw or "\x00" in raw or raw.startswith(("/", "\\")):
        return None

    rel_path = raw.replace("\\", os.sep).replace("/", os.sep)
    if os.path.isabs(rel_path):
        return None

    for segment in rel_path.split(os.sep):
        if not segment:
            continue
        seg_stem = os.path.splitext(segment)[0].rstrip(" .").lower()
        seg_first = segment.split(".", 1)[0].rstrip(" .").lower()
        if seg_stem in _WINDOWS_RESERVED_STEMS or seg_first in _WINDOWS_RESERVED_STEMS:
            return None

    try:
        base = os.path.realpath(base_dir)
        lexical = os.path.abspath(os.path.join(base, rel_path))
        candidate = os.path.realpath(lexical)
        resolved_base = os.path.normcase(base)
        if os.path.normcase(os.path.commonpath([resolved_base, os.path.normcase(lexical)])) != resolved_base:
            return None
        if os.path.normcase(os.path.commonpath([resolved_base, os.path.normcase(candidate)])) != resolved_base:
            return None
        # Refuse a planted symlink on the vault or on the way to this file.
        # The real macOS /var, /tmp, and /etc aliases are not planted.
        if path_has_untrusted_link(base_dir) or path_has_untrusted_link(lexical):
            return None
    except (OSError, ValueError):
        return None

    if must_exist and not os.path.exists(candidate):
        return None
    return candidate

def safe_file_in_dir(
    directory: str,
    filename: str,
    allowed_exts: set[str] | None = None,
    must_exist: bool = True,
) -> str | None:
    """Resolve a single filename inside a directory, rejecting subpaths."""
    name = str(filename or "").strip().replace("\\", "/")
    if not name or name in {".", ".."} or "/" in name or ":" in name or "\x00" in name or os.path.isabs(name):
        return None

    stem = os.path.splitext(name)[0].rstrip(" .").lower()
    first_stem = name.split(".", 1)[0].rstrip(" .").lower()
    if stem in _WINDOWS_RESERVED_STEMS or first_stem in _WINDOWS_RESERVED_STEMS:
        return None

    if allowed_exts is not None:
        allowed = {ext.lower() for ext in allowed_exts}
        if os.path.splitext(name)[1].lower() not in allowed:
            return None

    return resolve_under(directory, name, must_exist=must_exist)

def safe_vault_reference(
    relative_path: str,
    allowed_exts: set[str] | None = None,
    must_exist: bool = True,
) -> str | None:
    """Resolve a relative vault reference under brain/."""
    rel_path = str(relative_path or "").strip()
    if allowed_exts is not None:
        allowed = {ext.lower() for ext in allowed_exts}
        if os.path.splitext(rel_path)[1].lower() not in allowed:
            return None
    return resolve_under(BRAIN_DIR, rel_path, must_exist=must_exist)

def is_content_markdown(filename: str) -> bool:
    """Return True for vault content notes, excluding directory documentation."""
    return filename.endswith(".md") and filename != VAULT_README

def read_house_rules() -> str:
    with open(HOUSE_RULES, "r", encoding="utf-8") as f:
        return f.read()

def today() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d")

def now_slug() -> str:
    return datetime.datetime.now().strftime("%Y-%m%d-%H%M%S")
