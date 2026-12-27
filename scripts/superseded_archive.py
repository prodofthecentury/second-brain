"""Compressed history for superseded fact spans and note versions.
Facts are verbatim byte spans (PP-03), chosen by index, never by similarity
(DE-08). Nothing moves unless owner_approved is exactly True. There is no
delete function. Search skips this archive unless include_history is True.
"""
from __future__ import annotations
import hashlib, json, os, re
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile, ZipInfo
ARCHIVE_DIR = "superseded-archive"
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_FIELDS = ("path", "original_hash", "date_moved", "superseded_by")

class ArchiveError(Exception):
    """A safety check failed, so that call did not finish the move."""
def _fail(message: str) -> None:
    raise ArchiveError(message)
def _pointer() -> Path:
    return Path(__file__).resolve().parents[1] / "vault-path.txt"
def _live() -> Path | None:
    pointer = _pointer()
    if pointer.is_symlink(): _fail("refusing a symlinked vault pointer")
    if not pointer.is_file(): return None
    try:
        text = pointer.read_text(encoding="utf-8").strip()
        return Path(text).resolve() if text else None
    except OSError as exc: _fail(str(exc))
def _away(path: Path) -> Path:
    try: got = path.resolve()
    except OSError as exc: _fail(str(exc))
    live = _live()
    if live is not None and (got == live or live in got.parents or got in live.parents):
        _fail("refusing the original vault")
    return got
def _vault(vault: Path | str) -> Path:
    root = Path(vault)
    if root.is_symlink() or not root.is_dir(): _fail("vault copy must be a real directory")
    return _away(root)
def _rel(note_rel: str) -> str:
    path = PurePosixPath(str(note_rel).replace("\\", "/"))
    if path.is_absolute() or not path.parts or ".." in path.parts or path.parts[0] == ARCHIVE_DIR:
        _fail("note path must stay inside the vault copy and outside the archive")
    return path.as_posix()
def _note(root: Path, rel: str) -> Path:
    path = root.joinpath(*PurePosixPath(rel).parts)
    if path.is_symlink() or not path.is_file(): _fail("refusing a missing or symlinked note")
    got = _away(path)
    if root not in got.parents: _fail("note escapes the vault copy")
    return got
def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
def _folder(root: Path) -> Path:
    folder = root / ARCHIVE_DIR
    if folder.is_symlink(): _fail("refusing a symlinked archive")
    folder.mkdir(parents=True, exist_ok=True)
    return folder
def _store(root: Path, data: bytes) -> str:
    digest, member, zpath = _sha(data), _sha(data) + ".bin", _folder(root) / "items.zip"
    if zpath.is_symlink(): _fail("refusing a symlinked archive zip")
    info = ZipInfo(member); info.compress_type = ZIP_DEFLATED
    try:
        with ZipFile(zpath, "a", compression=ZIP_DEFLATED) as zf: zf.writestr(info, data)
        with ZipFile(zpath) as zf: got, kind = zf.read(member), zf.getinfo(member).compress_type
    except (OSError, BadZipFile, RuntimeError, ValueError) as exc: _fail(str(exc))
    if kind != ZIP_DEFLATED or got != data or _sha(got) != digest: _fail("zip readback failed")
    return member
def _append(root: Path, row: dict) -> None:
    path = _folder(root) / "manifest.jsonl"
    if path.is_symlink(): _fail("refusing a symlinked manifest")
    try:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n")
    except OSError as exc: _fail(str(exc))

def browse(vault: Path | str) -> list[dict]:
    """List manifest rows. Does not open the zip."""
    path = _vault(vault) / ARCHIVE_DIR / "manifest.jsonl"
    if path.is_symlink(): _fail("refusing a symlinked manifest")
    if not path.is_file(): return [] if not path.exists() else _fail("manifest is not a regular file") or []
    try: lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc: _fail(str(exc))
    rows: list[dict] = []
    for line in lines:
        if not line: continue
        try: row = json.loads(line)
        except json.JSONDecodeError as exc: _fail(str(exc))
        if not isinstance(row, dict) or any(key not in row for key in _FIELDS): _fail("manifest row is missing a required field")
        rows.append(row)
    return rows
def _read(path: Path) -> bytes:
    try: return path.read_bytes()
    except OSError as exc: _fail(str(exc))
def _splice(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".archive-tmp")
    if tmp.exists() or tmp.is_symlink(): _fail("temporary note already exists")
    try: tmp.write_bytes(data); os.replace(tmp, path)
    except OSError as exc:
        if tmp.exists() and not tmp.is_symlink():
            try: tmp.unlink()
            except OSError as cleanup: _fail(str(cleanup))
        _fail(str(exc))
    if _read(path) != data: _fail("note rewrite mismatch")
def _open(vault, note_rel: str, superseded_by: object, owner_approved: object, moved_on: str | None):
    if owner_approved is not True: _fail("owner approval is required; nothing moved")
    if not isinstance(superseded_by, str) or not superseded_by.strip(): _fail("superseded-by is required")
    if moved_on is None: moved_on = datetime.now(timezone.utc).date().isoformat()
    elif not isinstance(moved_on, str) or _DATE.fullmatch(moved_on) is None: _fail("date moved must be YYYY-MM-DD")
    root, rel = _vault(vault), _rel(note_rel)
    return root, rel, _note(root, rel), superseded_by, moved_on

def archive_fact(vault, note_rel: str, start: object, end: object, superseded_by: str, *, owner_approved: object = False, moved_on: str | None = None) -> dict:
    root, rel, path, by, day = _open(vault, note_rel, superseded_by, owner_approved, moved_on)
    raw = _read(path)
    if type(start) is not int or type(end) is not int or not (0 <= start < end <= len(raw)): _fail("span is not a verbatim slice of the note")
    span = raw[start:end]
    row = {"path": rel, "original_hash": _sha(span), "date_moved": day, "superseded_by": by, "kind": "fact", "zip_member": _store(root, span), "span_start": start, "span_end": end}
    _append(root, row); _splice(path, raw[:start] + raw[end:])
    return row

def archive_note_version(vault, note_rel: str, superseded_by: str, *, owner_approved: object = False, moved_on: str | None = None) -> dict:
    root, rel, path, by, day = _open(vault, note_rel, superseded_by, owner_approved, moved_on)
    raw = _read(path)
    if not raw: _fail("empty note")
    row = {"path": rel, "original_hash": _sha(raw), "date_moved": day, "superseded_by": by, "kind": "note-version", "zip_member": _store(root, raw)}
    _append(root, row)
    try: path.unlink()
    except OSError as exc: _fail(str(exc))
    return row

def restore_bytes(vault, original_hash: str) -> bytes:
    if not isinstance(original_hash, str) or len(original_hash) != 64: _fail("original hash is required")
    root, member = _vault(vault), original_hash + ".bin"
    rows = [row for row in browse(root) if row.get("original_hash") == original_hash]
    zpath = root / ARCHIVE_DIR / "items.zip"
    if not rows or rows[0].get("zip_member") != member or zpath.is_symlink() or not zpath.is_file(): _fail("manifest member does not match the hash")
    try:
        with ZipFile(zpath) as zf: data = zf.read(member)
    except (OSError, BadZipFile, RuntimeError, ValueError, KeyError) as exc: _fail(str(exc))
    if _sha(data) != original_hash: _fail("restore hash mismatch")
    return data
def _in_archive(root: Path, path: Path) -> bool:
    try: got = path.resolve()
    except OSError as exc: _fail(str(exc))
    archive = (root / ARCHIVE_DIR).resolve()
    return got == archive or archive in got.parents
def _history(flag: object) -> bool:
    if type(flag) is bool: return flag
    _fail("include_history must be exactly True or False")
def filter_retrieval_paths(vault, paths, *, include_history: object = False) -> list:
    history, root, kept = _history(include_history), _vault(vault), []
    for item in paths:
        full = Path(item)
        if not full.is_absolute(): full = root / full
        if history or not _in_archive(root, full): kept.append(item)
    return kept

def search(vault, query: str, *, include_history: object = False) -> list[dict]:
    if not isinstance(query, str) or not query: _fail("query is required")
    history, root, needle, hits = _history(include_history), _vault(vault), query.encode("utf-8"), []
    try: files = [p for p in root.rglob("*") if p.is_file() and not p.is_symlink() and not _in_archive(root, p)]
    except OSError as exc: _fail(str(exc))
    for path in files:
        if needle in _read(path): hits.append({"path": path.relative_to(root).as_posix(), "layer": "main"})
    if not history: return hits
    seen: set[str] = set()
    for row in browse(root):
        digest = str(row.get("original_hash"))
        if digest not in seen and needle in restore_bytes(root, digest):
            hits.append({"path": row["path"], "layer": "history", "original_hash": digest})
        seen.add(digest)
    return hits
