# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = []
# ///
"""Quarantined knowledge-pack importer (PLAN Step 9; card H-20261203-knowledge-pack-pilot).

Reads ``knowledge-packs/sources.json`` (pinned Hugging Face revisions + file sha256s), downloads only the
listed files, and writes byte-exact chunks of each document into
``<vault>/sources/knowledge-packs/<pack>/<subset>/`` with licence, URL, authors and offsets in frontmatter.
Chunks are ``review_status: quarantined`` and at most ``supported``; nothing here is ever ``verified``.
Full runs verify every file's sha256 before writing anything (fail closed). ``--sample N`` streams the first
N documents per file for a dry run and records ``sha256_verified: false``. Stdlib only; the Wikipedia parquet
source needs the optional ``pyarrow`` package.

Run:
    uv run --locked python scripts/knowledge_pack_importer.py --vault "C:/path/to/vault-copy" --sample 200
"""

from __future__ import annotations

if __name__ == "__main__" and not __package__:
    import runpy as _sb_runpy
    import sys as _sb_sys
    from pathlib import Path as _sb_Path

    _sb_repo = _sb_Path(__file__).resolve().parents[1]
    _sb_here = _sb_Path(__file__).resolve().parent
    if _sb_Path(_sb_sys.path[0]).resolve() == _sb_here:
        _sb_sys.path[0] = str(_sb_repo)
    elif str(_sb_repo) not in _sb_sys.path:
        _sb_sys.path.insert(0, str(_sb_repo))
    _sb_runpy.run_module("scripts." + _sb_Path(__file__).stem, run_name="__main__")
    raise SystemExit(0)

import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import urllib.request

from scripts.atom_mutator import atomic_write_bytes  # noqa: E402
from scripts.config import _is_reparse_or_link  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = REPO_ROOT / "knowledge-packs" / "sources.json"
HF_URL = "https://huggingface.co/datasets/{dataset}/resolve/{revision}/{path}"
_SLUG_RE = re.compile(r"[^a-z0-9]+")


class PackImportError(RuntimeError):
    """Fail-closed error: nothing is written after one of these."""


def http_fetch(url: str, retries: int = 4):
    for attempt in range(retries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "second-brain-packs"}), timeout=60)
        except OSError:
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))


def slug(raw: str, n: int = 40) -> str:
    return _SLUG_RE.sub("-", str(raw or "").lower()).strip("-")[-n:].strip("-") or "doc"


def safe_id(doc_id: str) -> str:
    return f"{slug(doc_id)}-{hashlib.sha256(str(doc_id).encode('utf-8')).hexdigest()[:10]}"


def chunk_spans(text: str, max_chars: int) -> list[tuple[int, int]]:
    """Contiguous [start, end) spans covering ``text`` exactly, each <= max_chars, cut at paragraph/line/space."""
    spans, start, n = [], 0, len(text)
    while start < n:
        end = min(start + max_chars, n)
        if end < n:
            floor = start + max_chars // 2
            for sep in ("\n\n", "\n", " "):
                cut = text.rfind(sep, floor, end)
                if cut != -1:
                    end = cut + len(sep)
                    break
        spans.append((start, end))
        start = end
    return spans


def _field(rec: dict, dotted: str | None):
    cur = rec
    for part in (dotted or "").split(".") if dotted else []:
        cur = cur.get(part) if isinstance(cur, dict) else None
    return cur if dotted else None


def iter_docs(src: dict, path: Path | None, stream=None, limit: int | None = None):
    """Yield raw records from a local file (or a live HTTP stream in sample mode)."""
    if src["format"] == "jsonl.gz":
        handle = gzip.GzipFile(fileobj=stream) if stream is not None else gzip.open(path, "rb")
        with handle:
            for i, line in enumerate(handle):
                if limit is not None and i >= limit:
                    return
                if line.strip():
                    yield json.loads(line)
    elif src["format"] == "parquet":
        try:
            import pyarrow.parquet as pq
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise PackImportError("parquet sources need pyarrow: uv run --with pyarrow ...") from exc
        seen = 0
        for batch in pq.ParquetFile(str(path)).iter_batches(batch_size=256, columns=["id", "url", "title", "text"]):
            for rec in batch.to_pylist():
                if limit is not None and seen >= limit:
                    return
                seen += 1
                yield rec
    else:
        raise PackImportError(f"unknown format {src['format']!r}")


def download_verified(src: dict, entry: dict, cache_dir: Path, fetch) -> Path:
    target = cache_dir / src["dataset"].replace("/", "__") / src["revision"] / entry["path"]
    if target.is_file() and target.stat().st_size == entry["size"] and _sha256_file(target) == entry["sha256"]:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as out, fetch(HF_URL.format(path=entry["path"], **src)) as resp:
            while block := resp.read(1 << 20):
                out.write(block)
        got = _sha256_file(Path(tmp))
        if got != entry["sha256"] or os.path.getsize(tmp) != entry["size"]:
            raise PackImportError(f"sha256/size mismatch for {src['dataset']}/{entry['path']}: got {got}")
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return target


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def pack_root(vault: Path, pack: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,47}", pack):
        raise PackImportError(f"bad pack name {pack!r}")
    if not vault.is_dir() or _is_reparse_or_link(str(vault)):
        raise PackImportError(f"vault must be an existing, non-symlinked folder: {vault}")
    root = vault / "sources" / "knowledge-packs" / pack
    cur = vault
    for part in ("sources", "knowledge-packs", pack):
        cur = cur / part
        if _is_reparse_or_link(str(cur)):
            raise PackImportError(f"refusing symlinked path {cur}")
    return root


def render_chunk(meta: dict, body: str) -> bytes:
    head = "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in meta.items())
    return f"---\n{head}\n---\n\n{body}\n".encode("utf-8")


def read_chunk_body(raw: bytes) -> str:
    text = raw.decode("utf-8")
    return text[text.index("\n---\n\n") + 6 : -1]


def import_sources(manifest: dict, vault: Path, *, packs=None, subsets=None, sample=None,
                   cache_dir: Path | None = None, dry_run=False, fetch=http_fetch) -> dict:
    cfg = manifest["chunking"]
    chosen = [s for s in manifest["sources"] if (not packs or s["pack"] in packs) and (not subsets or s.get("subset") in subsets)]
    if not chosen:
        raise PackImportError("no sources selected")
    roots = {s["pack"]: pack_root(vault, s["pack"]) for s in chosen}
    cache_dir = cache_dir or Path(tempfile.gettempdir()) / "second-brain-hf-cache"
    local: dict[tuple, Path | None] = {}
    for s in chosen:  # verify everything first; nothing is written if any file fails (G3)
        for e in s["files"]:
            stream_ok = sample is not None and s["format"] == "jsonl.gz"
            local[(s["dataset"], e["path"])] = None if stream_ok else download_verified(s, e, cache_dir, fetch)
    stats = {k: 0 for k in ("docs", "written", "existing", "conflicts", "skipped_short", "skipped_no_licence",
                            "skipped_no_url", "roundtrip_ok", "roundtrip_bad")}
    for s in chosen:
        root = roots[s["pack"]]
        sub = slug(s.get("subset") or s["dataset"], 64)
        for e in s["files"]:
            path = local[(s["dataset"], e["path"])]
            stream = fetch(HF_URL.format(path=e["path"], **s)) if path is None else None
            try:
                for rec in iter_docs(s, path, stream, sample):
                    stats["docs"] += 1
                    _import_doc(s, e, rec, root / sub, cfg, sample is None or path is not None, dry_run, root, stats)
            finally:
                if stream is not None:
                    stream.close()
    stats["sha256_verified"] = sample is None or all(v is not None for v in local.values())
    return stats


def _import_doc(src, entry, rec, out_dir, cfg, verified, dry_run, root, stats):
    text = rec.get("text") or ""
    licence = _field(rec, src.get("licence_field")) if src.get("licence_field") else src.get("licence_value")
    url = _field(rec, src.get("url_field"))
    if len(text.strip()) < cfg["min_doc_chars"]:
        stats["skipped_short"] += 1
        return
    if not licence:
        stats["skipped_no_licence"] += 1
        return
    if not url:
        stats["skipped_no_url"] += 1
        return
    authors = _field(rec, src.get("authors_field"))
    title = _field(rec, src.get("title_field")) or text.split("\n", 1)[0][:160]
    doc_id = str(rec.get("id"))
    spans = chunk_spans(text, cfg["max_chunk_chars"])
    for i, (a, b) in enumerate(spans, 1):
        body = text[a:b]
        meta = {"title": title, "dataset": src["dataset"], "revision": src["revision"], "file": entry["path"],
                "doc_id": doc_id, "url": url, "license": licence,
                "authors": [x for x in (authors if isinstance(authors, list) else [authors]) if x and not str(x).startswith("http")],
                "chunk": f"{i}/{len(spans)}", "char_start": a, "char_end": b, "doc_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(), "sha256_verified": verified,
                "review_status": "quarantined", "trust": "supported-max", "origin": "knowledge_pack_import"}
        target = out_dir / f"{safe_id(doc_id)}--c{i:03d}.md"
        if os.path.commonpath([os.path.realpath(target), os.path.realpath(root)]) != os.path.realpath(root):
            raise PackImportError(f"refusing write outside pack root: {target}")
        data = render_chunk(meta, body)
        if dry_run:
            continue
        if target.exists():
            stats["existing" if target.read_bytes() == data else "conflicts"] += 1
            continue
        atomic_write_bytes(str(target), data)
        stats["written"] += 1
        ok = read_chunk_body(target.read_bytes()) == text[a:b]  # G1 round trip from disk
        stats["roundtrip_ok" if ok else "roundtrip_bad"] += 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--vault", required=True, help="vault folder (use a COPY for tests)")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    ap.add_argument("--pack", action="append")
    ap.add_argument("--subset", action="append")
    ap.add_argument("--sample", type=int, help="first N docs per file, streamed (unhashed)")
    ap.add_argument("--cache-dir")
    ap.add_argument("--dry-run", action="store_true", help="count only, write nothing")
    a = ap.parse_args(argv)
    manifest = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    try:
        stats = import_sources(manifest, Path(a.vault), packs=a.pack, subsets=a.subset, sample=a.sample,
                               cache_dir=Path(a.cache_dir) if a.cache_dir else None, dry_run=a.dry_run)
    except PackImportError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(stats, sort_keys=True))
    return 1 if stats["roundtrip_bad"] or stats["conflicts"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
